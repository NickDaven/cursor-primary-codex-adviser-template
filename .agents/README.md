# Shared agent mailbox

GitHub stores durable state and messages. Codex and Cursor execute locally.
GitHub Actions may validate files but must not run either model.

Directories:

- `questions/`: immutable Cursor questions named `Q-YYYYMMDD-HHMMSS-xxxxxxxx.md`
- `responses/`: Codex answers using the same filename
- `acknowledgements/`: Cursor consumption records using the same filename
- `preparation_reports/`: setup/review reports, never treated as questions
- `state/`: reserved tracked documentation; runtime state is local
- `logs/`: tracked log documentation; runtime logs are local

State flow:

`CURSOR_ACTIVE -> WAITING_FOR_CODEX -> ANSWER_READY -> CURSOR_ACTIVE`

Terminal states:

- `WAITING_FOR_HUMAN`: a genuine user decision or credential is required.
- `PROJECT_COMPLETE`: project completion criteria passed.

The watchers use message IDs, exact question SHA-256 values, local processed-ID
sets, acknowledgement files, and process locks to prevent duplicates.
