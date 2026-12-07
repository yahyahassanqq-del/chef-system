# Selective native advice

Run `python .\chef.pyz --root $project escalate $task 'What should we verify?'` on a classified plan. The command reports the selected tier, current file hashes and reasons. Ordinary QUICK tasks finish this check locally. Risk signals, multiple failures on the same scope, and multidisciplinary decisions select the specialist tier. An ordinary ADVISE plan selects the routine tier.

To send one question, use the native executable discovered in the integration instructions and model IDs supported by the operator's account.

```powershell
python .\chef.pyz --root $project escalate $task 'What should we verify?' --backend codex --executable $codexExe --routine-model $routineModel --specialist-model $specialistModel --authorize-native
```

The operator assigns tier models. The ledger labels the selection as a requested model. The native host chooses the child runtime. A consultation sends the operator's question, task identifier, scope paths and hashes, and routing signals. Source file bodies stay local. Each authorized invocation may consume account usage. An incomplete request appears in the ledger without a result. Review and test requirements continue through the acceptance gate.
