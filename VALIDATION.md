# Validation

16 unittest cases passed locally on Python 3.12. The default CLI completed and generated JSON, Markdown, and trace artifacts. Tests exercise the live HTTP request/response contract against a controlled local server. Real OpenAI inference was not tested: no API key was configured. The default demo is explicitly scripted.

The ZIP is checked for archive integrity and path safety, extracted into a fresh directory, and its tests and demo are rerun from that extraction. Example reports and test logs are included. CI configuration is provided; a local test result does not claim a GitHub CI run has completed.
