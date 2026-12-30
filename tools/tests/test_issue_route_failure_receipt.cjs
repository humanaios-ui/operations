// Offline replay of the trusted issue-route receipt body; no network or ledger writes.
// Run: node tools/tests/test_issue_route_failure_receipt.cjs [workflow path]
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const workflow = fs.readFileSync(process.argv[2] ||
  path.resolve(__dirname, '../../.github/workflows/repository-admission-gate.yml'), 'utf8');
const job = workflow.split('  issue_mutate:\n')[1].split('  lifecycle_mutate:\n')[0];
assert.ok(job.includes('if: $' + '{{ always() && !cancelled() }}'));
const code = job.split('          script: |\n')[1].split('\n')
  .filter(line => line.trim()).map(line => line.slice(12)).join('\n');
const cases = [
  [
    "missing_state",
    {
      "PRIOR_VERIFY_OUTCOME": "success",
      "COMMAND_OUTCOME": "failure",
      "FAILURE_REASON": "ADMISSION_STATE_REQUIRED"
    },
    "REJECTED"
  ],
  [
    "other_failure",
    {
      "PRIOR_VERIFY_OUTCOME": "success",
      "COMMAND_OUTCOME": "failure"
    },
    "COMMAND_FAILED"
  ],
  [
    "prior_failed",
    {
      "PRIOR_VERIFY_OUTCOME": "failure"
    },
    "EXECUTION_FAILED"
  ],
  [
    "duplicate",
    {
      "PRIOR_VERIFY_OUTCOME": "success",
      "COMMAND_OUTCOME": "success",
      "SHOULD_MUTATE": "false",
      "REASON": "DUPLICATE_COMMAND"
    },
    "NO_OP"
  ],
  [
    "post_failed",
    {
      "PRIOR_VERIFY_OUTCOME": "success",
      "COMMAND_OUTCOME": "success",
      "SHOULD_MUTATE": "true",
      "POST_VERIFY_OUTCOME": "failure",
      "COMMIT_OUTCOME": "success",
      "NEW_STATE_SHA": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "EXECUTION_FAILED"
  ],
  [
    "push_failed",
    {
      "PRIOR_VERIFY_OUTCOME": "success",
      "COMMAND_OUTCOME": "success",
      "SHOULD_MUTATE": "true",
      "POST_VERIFY_OUTCOME": "success",
      "COMMIT_OUTCOME": "failure",
      "NEW_STATE_SHA": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "STATE_COMMIT_UNVERIFIED"
  ],
  [
    "missing_sha",
    {
      "PRIOR_VERIFY_OUTCOME": "success",
      "COMMAND_OUTCOME": "success",
      "SHOULD_MUTATE": "true",
      "POST_VERIFY_OUTCOME": "success",
      "COMMIT_OUTCOME": "success",
      "NEW_STATE_SHA": ""
    },
    "STATE_COMMIT_UNVERIFIED"
  ],
  [
    "valid_commit",
    {
      "PRIOR_VERIFY_OUTCOME": "success",
      "COMMAND_OUTCOME": "success",
      "SHOULD_MUTATE": "true",
      "POST_VERIFY_OUTCOME": "success",
      "COMMIT_OUTCOME": "success",
      "NEW_STATE_SHA": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "STATE_EVENT_COMMITTED"
  ],
  [
    "ambiguous_output",
    {
      "PRIOR_VERIFY_OUTCOME": "success",
      "COMMAND_OUTCOME": "success",
      "SHOULD_MUTATE": "TRUE",
      "POST_VERIFY_OUTCOME": "success",
      "COMMIT_OUTCOME": "success",
      "NEW_STATE_SHA": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "EXECUTION_FAILED"
  ],
  [
    "forged_commit",
    {
      "PRIOR_VERIFY_OUTCOME": "failure",
      "COMMAND_OUTCOME": "success",
      "SHOULD_MUTATE": "true",
      "POST_VERIFY_OUTCOME": "success",
      "COMMIT_OUTCOME": "success",
      "NEW_STATE_SHA": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "EXECUTION_FAILED"
  ],
  [
    "invalid_hash",
    {
      "PRIOR_VERIFY_OUTCOME": "success",
      "COMMAND_OUTCOME": "success",
      "SHOULD_MUTATE": "true",
      "POST_VERIFY_OUTCOME": "success",
      "COMMIT_OUTCOME": "success",
      "NEW_STATE_SHA": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
    },
    "STATE_COMMIT_UNVERIFIED"
  ],
  [
    "skipped_command",
    {
      "PRIOR_VERIFY_OUTCOME": "success",
      "COMMAND_OUTCOME": "skipped",
      "SHOULD_MUTATE": "true",
      "POST_VERIFY_OUTCOME": "success",
      "COMMIT_OUTCOME": "success",
      "NEW_STATE_SHA": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "EXECUTION_FAILED"
  ],
  [
    "post_skipped",
    {
      "PRIOR_VERIFY_OUTCOME": "success",
      "COMMAND_OUTCOME": "success",
      "SHOULD_MUTATE": "true",
      "POST_VERIFY_OUTCOME": "skipped",
      "COMMIT_OUTCOME": "success",
      "NEW_STATE_SHA": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    },
    "EXECUTION_FAILED"
  ]
];
(async () => {
  for (const [name, env, expected] of cases) {
    const calls = [];
    const github = { rest: { issues: { createComment: async value => calls.push(value) } } };
    const context = {
      repo: { owner: 'fixture', repo: 'fixture' }, issue: { number: 923 },
      runId: 123, payload: { comment: { id: 456 } },
    };
    await new AsyncFunction('process', 'github', 'context', code)({ env }, github, context);
    assert.equal(calls.length, 1, name);
    const receipt = calls[0].body;
    const tick = String.fromCharCode(96);
    assert.ok(receipt.includes('- Result: ' + tick + expected + tick + '\n'), name);
    assert.ok(receipt.includes('- Merge authority: ' + tick + 'false' + tick), name);
    assert.ok(receipt.includes('- Authority effect: ' + tick +
      (expected === 'STATE_EVENT_COMMITTED' ? 'ADMISSION_ROUTING_ONLY' : 'NONE') + tick), name);
    assert.ok(receipt.includes('- Workflow run: 123'), name);
    assert.ok(receipt.includes('- Source comment: 456'), name);
    console.log(name + ' PASS');
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
