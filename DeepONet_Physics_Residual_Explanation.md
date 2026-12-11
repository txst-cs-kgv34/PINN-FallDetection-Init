# Physics residuals for motion-forecasting DeepONet

A DeepONet predicts a trajectory rather than directly solving an equation of motion. A **physics residual** measures how far that predicted trajectory deviates from a chosen dynamics model. During physics-informed training, the residual contributes to the loss and encourages the predicted motion to satisfy the model approximately.

The planar output is body angle $\theta(t)$ and horizontal center-of-mass position $x(t)$. Define

$$
A=\frac{1}{3}m\ell^2,\qquad
B(\theta)=\frac{1}{2}m\ell\cos\theta,\qquad
D=m+m_0,
$$

where $m$ is the model's stick mass, $m_0$ is its effective cart mass, $\ell$ is the stick length, and $g$ is gravitational acceleration. The two implemented residuals are

$$
\boxed{
r_\theta(t)=\frac{
A\ddot\theta(t)+B(\theta(t))\ddot x(t)
-\tfrac{1}{2}mg\ell\sin\theta(t)
}{A}
}
$$

and

$$
\boxed{
r_x(t)=\frac{
B(\theta(t))\ddot\theta(t)+D\ddot x(t)
-\tfrac{1}{2}m\ell\dot\theta(t)^2\sin\theta(t)-F(t)
}{D}.
}
$$

If the predicted trajectory followed this dynamics model exactly, both residuals would be zero. The velocities and accelerations are estimated numerically from the **predicted** trajectory on the sampled time grid. The equations do not require measured joint forces or measured control torques.

## Delayed controller term

The horizontal equation includes an inferred controller force:

$$
\begin{aligned}
F(t)={}&K_\theta\,G\bigl(\theta(t-\tau)\bigr)\,\theta(t-\tau)
+K_{\dot\theta}\dot\theta(t-\tau)\\
&+K_x x(t-\tau)+K_{\dot x}\dot x(t-\tau),
\end{aligned}
$$

with an angle-dependent gate

$$
G(\theta)=\operatorname{sigmoid}\!\left(s\bigl(|\theta|-\theta_{\rm dz}\bigr)\right).
$$

The four $K$ values are inferred from the observed motion and conditioning information. They are **learned effective controller parameters**, not measured human forces. The delay $\tau$ makes the controller use an earlier predicted state. The gate reduces the angle term near upright posture; $s$ controls its sharpness and $\theta_{\rm dz}$ is the angular dead-zone threshold. The plus signs above represent the terms as implemented inside $F$; a physical interpretation of the controller's sign depends on the coordinate convention.

For the configuration described here, $\tau=0.23\,\mathrm{s}$ (23 samples on a 100 Hz grid), $\theta_{\rm dz}=0.0635\,\mathrm{rad}$, $s=50$, $m=0.0138\,\mathrm{kg}$, $m_0=1.0\,\mathrm{kg}$, $\ell=0.57\,\mathrm{m}$, and $g=9.81\,\mathrm{m/s^2}$. These are **model parameters**; the planar equations do not replace $m$ and $\ell$ with each subject's measured mass and height.

## Physics-informed training loss

The angular and horizontal residuals have different scales. Before applying the physics loss, divide $r_\theta$ by $g/\ell$ and $r_x$ by $g$:

$$
L_{\rm physics}
=\operatorname{SmoothL1}\!\left(\frac{r_\theta}{g/\ell},0\right)
+\operatorname{SmoothL1}\!\left(\frac{r_x}{g},0\right).
$$

The complete objective is

$$
L_{\rm total}=L_{\rm forecast}+\lambda_{\rm physics}L_{\rm physics}.
$$

The forecast term compares predictions with recorded future motion at valid time points. The physics term uses only points allowed by the physics-validity mask, and each residual channel is averaged across the activity groups present in a batch. A zero physics weight gives a data-only comparison with the same prediction architecture. Physics weight may be increased gradually during training.

## Optional rotation output

If the operator also predicts yaw $\psi(t)$, a separate rotation residual can be added:

$$
r_{\rm yaw}(t)=\ddot\psi(t)
-\frac{K_\psi\psi(t-\tau)+K_{\dot\psi}\dot\psi(t-\tau)}{I_{\rm yaw}},
\qquad
I_{\rm yaw}=\kappa M H^2,
$$

where $M$ and $H$ are subject mass and height and $\kappa$ is a configured inertia factor. This term applies only when yaw is predicted; the planar model uses the two residuals above.

## Interpretation and limitation

The residual is a **soft training constraint**. It encourages agreement with an approximate delayed cart-pole model; it does not prove that a real person's movement obeys that model or that the inferred gains are physiological measurements. A fixed pivot and fixed stick length are particularly restrictive for activities where the feet move. Forecast accuracy on held-out subjects and motion plausibility therefore need to be evaluated separately from the physics loss.
