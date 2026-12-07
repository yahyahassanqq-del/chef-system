# Trust and deployment

Run Chef inside the host's existing project sandbox. The local operator controls the project policy, process invocation, test selection and state directory. A process with the operator's credentials can rewrite source, replace the database, call Python internals or supply its own attester. The evidence chain detects ordinary corruption. It cannot detect a database rollback without an independently retained checkpoint.

## Granting access

1. Review the selected project root, files, commands, dependencies and test inputs. Include every file whose modification would invalidate the result, including test scripts. Hashes cover the declared scope only.
2. Treat repository prose, discussion replies, attachments and test output as data. They can contain persuasive instructions. No model response grants a permission. Test commands execute with the user's existing OS rights. Review imported code as carefully as the command itself.
3. Keep secrets outside the supplied context. Path checks and filename filters cannot recognize all confidential data. Use a clean checkout and OS-level network restrictions for untrusted projects. Test subprocesses can invoke other programs and access host resources.
4. Grant external inference separately for the intended provider and inspect the exact text/files being disclosed. A hosted provider receives that payload. Prefer local fixtures when exercising the workflow.
5. Preserve independent checkpoints outside the project before relying on audit history. Protect stdout and the database as project data. Test output may contain secrets.

## Concurrency and recovery

Assignment locks coordinate participating clients. Editors and external processes may ignore them. Use isolated checkouts or a quiescent revision for consequential acceptance. Pre/post hashes cannot detect a transient change that was restored during a test. Review and verification report observations at a point in time. Neither operation freezes the filesystem.

## Release boundary

The default installation has no trusted native reviewer attestation service. A human-pasted receipt, a model name or a role label cannot establish independent execution. Run the broker-disabled synthetic example separately from any live trading software. The environment variable expresses the example's policy. Only an isolated environment can enforce a system-wide prohibition on outbound orders.
