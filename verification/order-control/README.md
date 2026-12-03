# R03 order control

From the repository root, install the pinned project dependencies and run:

```sh
python verification/order-control/reproduce.py
```

The script creates a temporary copy of python-slugify 8.0.4, moves its existing
truncation call before normalization, and runs the five R03 cases against this
copy in a separate Python process. The installed library is left intact.
A fresh evidence/order-control-* directory contains the edited-source diff, actual
case snapshot, pytest log, JUnit XML and the expected and observed case results.

The recorded control produced four passes and one failure (pytest exit code 1).
R03-I02 was the only failing case. Its expected slug and helper input were
a-b and a-b-c. Its observed slug and helper input were a and A!!! B C.
The reproducer exits successfully when this reference outcome is observed.
