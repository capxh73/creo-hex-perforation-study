# Independent verification

[check_result.py](check_result.py) combines [global Boolean comparison](check.py) with [per-opening cap checks](check_full_loops.py). [test_negative.py](test_negative.py) tests the acceptance oracle against two positive and eight deliberately incorrect solids. No Creo execution plugin is needed.

From repository root using Python with CadQuery 2.7.0 installed:

```bash
python -m pip install -r requirements.txt
python verification/check_result.py fixtures/F01-small experiments/F01-personal-creo10/F01-rigid-actual.stp
python verification/test_negative.py
```

For all repeated F02 exports and the save/reopen test, extract the complete [v1.0.0 Release](https://github.com/capxh73/creo-hex-perforation-study/releases/tag/v1.0.0) bundle and use its own root directory.
