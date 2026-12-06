# Data contract
No data committed. The v1.1 CLI refuses custody paths in Git checkouts. Store packets, keys and responses in separate restricted locations outside the repository. The private key includes seed and labels and must not be sent to the operator or model before responses are sealed.
Response envelope (JSON):
```json
{"commitment":"<packet commitment>","metadata":{"model":"name","version":"exact model or UNKNOWN","interface":"API or manual","system_prompt":"exact or UNKNOWN","sampling":"settings or UNKNOWN","tools":"disabled","started_utc":"ISO UTC","ended_utc":"ISO UTC","operator":"pseudonym","custodian":"different pseudonym"},"responses":[{"id":"opaque trial id from packet","raw":"{\"target_present\":false,\"confidence\":0.1,\"reason\":\"example\"}"}]}
```
Raw is exact response, not repaired JSON. Failed calls: omit ID and record failure in run log; do not retry after viewing response. Record deviations separately. Seal raw response file SHA-256, UTC time and custodian receipt before key reveal. No real personal data, secrets, private chats or provider credentials. UNKNOWN metadata is a review blocker where it affects comparability. Never commit private key, credentials, or raw production logs. Only sanitized aggregate outcomes with approval.
