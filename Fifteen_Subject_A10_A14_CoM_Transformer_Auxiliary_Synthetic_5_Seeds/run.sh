#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -n "${FALL_DETECTOR_PYTHON:-}" ]]; then
  PYTHON_BIN="${FALL_DETECTOR_PYTHON}"
elif [[ -n "${VIRTUAL_ENV:-}" ]]; then
  PYTHON_BIN="${VIRTUAL_ENV}/bin/python"
else
  PYTHON_BIN="${FALL_DETECTOR_VENV:-${HOME}/.venv}/bin/python"
fi
if [[ ! -x "${PYTHON_BIN}" ]]; then
  echo "Python not found: ${PYTHON_BIN}. Activate your environment or set FALL_DETECTOR_PYTHON." >&2
  exit 1
fi
TASK_NAME="${1:-}"
if [[ -z "${TASK_NAME}" ]]; then echo "Usage: ./run.sh {setup|test|validate|smoke|pilot|full|train|compare|package-results} [arguments]"; exit 2; fi
shift
cd "${ROOT_DIR}"
case "${TASK_NAME}" in
  setup) "${PYTHON_BIN}" -m pip install -r requirements.txt ;;
  test) "${PYTHON_BIN}" -m unittest discover -s tests -v ;;
  validate) "${PYTHON_BIN}" validate_setup.py "$@" ;;
  smoke) "${PYTHON_BIN}" smoke_test.py "$@" ;;
  pilot|train) "${PYTHON_BIN}" train_auxiliary.py "$@" ;;
  full) "${PYTHON_BIN}" train_auxiliary.py --full "$@" ;;
  compare) "${PYTHON_BIN}" compare_auxiliary.py "$@" ;;
  package-results) "${PYTHON_BIN}" package_results.py "$@" ;;
  *) echo "Unknown command: ${TASK_NAME}" >&2; exit 2 ;;
esac
