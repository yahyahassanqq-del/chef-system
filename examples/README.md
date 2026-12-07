# ForgeFlowFX synthetic fee review

From the extracted source directory run `python -m examples.fx_review`. This creates a fresh temporary project, runs the local gate and prints its checkpoint history. The fixture has no broker adapter. Every check requires FFX_NO_BROKER_ORDERS=1. The synthetic implementation loses precision on a positive balance and clamps negative balances to zero. The corrected implementation subtracts decimal inputs exactly.

The fee calculation warrants financial-risk review. The demo designates a required risk reviewer, stores executable checks and reopens the checkpoint before replacing the implementation. A critical finding vetoes the first revision. After the fix, a passing arithmetic check still leaves an independent review outstanding.

## Comparison

Run `python -m examples.evaluate`. Each row binds one predefined review checklist to a fixture revision. Every check launches a fresh interpreter and records its exit status, output and elapsed wall time. One nominal smoke check misses both seeded defects. The precision example detects floating-point loss. The loss example detects clamping. The corrected control should pass all three.

The checklist selection is scripted. These results measure case coverage, not model quality, production defect rates, review independence or framework superiority. All profiles use zero provider calls. Upstream methodologies were examined separately in the research inventory. No paid or native-client benchmark was run.
