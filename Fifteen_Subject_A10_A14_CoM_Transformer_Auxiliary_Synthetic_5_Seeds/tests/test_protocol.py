import unittest
import copy
from types import SimpleNamespace
import torch
import numpy as np
from auxiliary import PairedSampler,auxiliary_loss,auxiliary_batchnorm,ACTIVITIES
from model import CoMTemporalTransformer
from provenance import audit

class ProtocolTests(unittest.TestCase):
    def setUp(self):torch.set_num_threads(2)
    def test_zero_weight_is_original_balanced_bce(self):
        x=torch.linspace(-2,2,60,requires_grad=True); y=torch.tensor([0.]*30+[1.]*30)
        loss,_=auxiliary_loss(x,y,None,0)
        expected=torch.nn.functional.binary_cross_entropy_with_logits(x,y)
        torch.testing.assert_close(loss,expected)
        torch.testing.assert_close(torch.autograd.grad(loss,x,retain_graph=True)[0],torch.autograd.grad(expected,x)[0])
    def test_weighted_loss_gradients(self):
        x=torch.randn(60,requires_grad=True);s=torch.randn(30,requires_grad=True);y=torch.tensor([0.]*30+[1.]*30);alpha=.25
        loss,_=auxiliary_loss(x,y,s,alpha)
        gx,gs=torch.autograd.grad(loss,(x,s))
        weights=torch.tensor([.5/30]*30+[.5/(1+alpha)/30]*30)
        torch.testing.assert_close(gx,(x.sigmoid()-y)*weights)
        torch.testing.assert_close(gs,(s.sigmoid()-1)*(.5*alpha/(1+alpha)/30))
    def test_synthetic_batchnorm_does_not_update_buffers(self):
        m=CoMTemporalTransformer(window_length=8);m.train(); x=torch.randn(60,8,2);mask=torch.ones(60,8,dtype=torch.bool)
        m(x,mask); before={k:v.clone() for k,v in m.named_buffers()}
        with auxiliary_batchnorm(m):m(x+8,mask).sum().backward()
        for k,v in m.named_buffers():torch.testing.assert_close(v,before[k])
        self.assertTrue(m.input_projection[1].training)
        self.assertIsNotNone(m.input_projection[0].weight.grad)
    def test_sampler_real_stream_independent_of_synthetic_count(self):
        def dataset(rows):return SimpleNamespace(rows=rows,specs=[SimpleNamespace(row_index=i,start=0,end=8) for i in range(len(rows))])
        real=dataset([{'source_kind':'real_adl','sample_id':f'd{i}'} for i in range(35)]+[{'source_kind':'real_fall','activity_code':a,'sample_id':a+str(i)} for a in ACTIVITIES for i in range(7)])
        syn=dataset([{'source_kind':'synthetic_fall','activity_code':a,'synthetic_family_id':a+str(i),'sample_id':a+str(i)+str(j)} for a in ACTIVITIES for i in range(8) for j in range(2)])
        a=list(PairedSampler(real,syn,11,30).batches(2,8));b=list(PairedSampler(real,syn,11,60).batches(2,8))
        self.assertEqual([r for r,s in a],[r for r,s in b])
        for ri,si in a:
            self.assertEqual(sum(real.rows[i]['source_kind']=='real_adl' for i in ri),30)
            for act in ACTIVITIES:
                self.assertEqual(sum(real.rows[i].get('activity_code')==act for i in ri),6)
                self.assertEqual(sum(syn.rows[i]['activity_code']==act for i in si),6)
    def test_known_generator_overlap_is_detected(self):
        report=audit({'train':[{'source_kind':'synthetic_fall','sample_id':'demo','generator_fold':'1','model_group':'planar'}]}, {'validation':{'S44'},'test':{'S56'}},{'paired_subject_groups':{}})
        self.assertFalse(report['strict_pass']);self.assertEqual(report['samples_with_generator_overlap'],1)
    def test_bad_batch_is_rejected(self):
        with self.assertRaises(ValueError):auxiliary_loss(torch.zeros(60),torch.zeros(60),None,0)

if __name__=='__main__':unittest.main()
