import json
import unittest

from chefcore.claude_native import AGENT, argv, parse


def fixture():
    def event(kind, **data):
        return dict(type=kind, session_id="parent", **data)

    def message(kind, *content, **data):
        return event(kind, message={"content": list(content)}, **data)

    return [
        event("system", subtype="init"),
        message("assistant", {"type": "tool_use", "name": "Agent", "id": "toolu_1",
                              "input": {"subagent_type": AGENT, "prompt": "packet"}}),
        event("system", subtype="task_started", tool_use_id="toolu_1", task_id="child"),
        message("assistant", {"type": "text", "text": '{"decision":"reject"}'},
                parent_tool_use_id="toolu_1", agent_id="child"),
        message("user", {"type": "tool_result", "tool_use_id": "toolu_1",
                         "content": "model text is not the identity"}),
        message("assistant", {"type": "text", "text": '{"decision":"approve"}'}),
        event("result", subtype="success", is_error=False),
    ]


class ClaudeNativeTests(unittest.TestCase):
    def test_reads_forwarded_child_not_parent(self):
        self.assertEqual(parse(fixture(), "packet"), ("parent", "child", '{"decision":"reject"}'))

    def test_missing_child_forged_by_parent(self):
        events = fixture()
        del events[3]
        with self.assertRaises(ValueError):
            parse(events)

    def test_rejects_unmatched_identity(self):
        for field, value in (("agent_id", "other"), ("parent_tool_use_id", "wrong"),
                             ("session_id", "elsewhere")):
            with self.subTest(field=field):
                events = fixture()
                events[3][field] = value
                with self.assertRaises(ValueError):
                    parse(events)

    def test_rejects_incomplete_error_or_extra_tool_use(self):
        events = fixture()
        with self.assertRaises(ValueError):
            parse(events[:-1])
        events[4]["message"]["content"][0]["is_error"] = True
        with self.assertRaises(ValueError):
            parse(events)
        events = fixture()
        events[3]["message"]["content"].append({"type": "tool_use", "name": "Bash"})
        with self.assertRaises(ValueError):
            parse(events)

    def test_exact_delegated_prompt(self):
        with self.assertRaises(ValueError):
            parse(fixture(), "different revision packet")

    def test_argv_limits_tools(self):
        args = argv("claude.exe")
        self.assertEqual(args[args.index("--tools") + 1], "Agent")
        self.assertEqual(json.loads(args[args.index("--agents") + 1])[AGENT]["tools"], [])
        self.assertIn("--restricted", args)
        self.assertIn("--strict-mcp-config", args)
        self.assertIn("--forward-subagent-text", args)
