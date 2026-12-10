import argparse
import base64
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

import run_onmyoji as runner


BOOK = runner.read_json(runner.ROOT / "playbook.json")


def view(screen, action="wait", **fields):
    return {"screen": screen, "action": action, **fields}


class WorkflowTest(unittest.TestCase):
    def test_window_loop_stops_after_first_reward_and_saves_evidence(self):
        class Window:
            def __init__(self):
                self.captures = 0
                self.clicks = 0

            def capture(self):
                self.captures += 1
                return str(self.captures).encode(), "region"

            def click(self, region, x, y):
                self.clicks += 1
                return True

        states = [
            view("courtyard"),
            view("lineup", "start_battle", label="准备", is_exploration=True, x=400, y=650),
            view("victory"),
            view("handbook", "claim_free", label="领取", claim_id="handbook-1",
                 gain_tickets=5, tickets=10, x=800, y=400),
            view("receipt", gain_tickets=5, tickets=15),
        ]
        session = Window()
        with tempfile.TemporaryDirectory() as directory:
            args = argparse.Namespace(apply=True, through_reserve=False, max_steps=6,
                                      state=Path(directory) / "progress.json")
            with (patch.object(runner, "get_observation", side_effect=states),
                  patch.object(runner.time, "sleep"), redirect_stdout(io.StringIO())):
                self.assertEqual(runner.run_window(args, BOOK, runner.fresh_state(BOOK), session), 0)
            saved = runner.read_json(args.state)
            self.assertEqual(saved["completed_stage_ids"], BOOK["evaluation"]["first_run"])
            self.assertEqual(saved["mystery_amulets"], 15)
            self.assertTrue(Path(saved["claim_log"][0]["screenshot"]).is_file())
            self.assertEqual(session.clicks, 2)

    def test_first_run_preserves_stage_until_real_results(self):
        state = runner.fresh_state(BOOK)
        self.assertTrue(runner.apply_observation(state, view("courtyard"), BOOK))
        self.assertEqual(state["current_stage_id"], "first_exploration")
        self.assertFalse(runner.apply_observation(state, view("victory"), BOOK))
        self.assertTrue(runner.apply_observation(
            state, view("victory", is_exploration=True), BOOK
        ))
        self.assertEqual(state["current_stage_id"], "claim_first_reward")
        preview = view("handbook", "navigate", label="前往", gain_tickets=5)
        self.assertFalse(runner.apply_observation(state, preview, BOOK))
        self.assertEqual(state["claim_log"], [])
        claim = view("handbook", "claim_free", label="领取", claim_id="handbook-1",
                     gain_tickets=5, gain_jade=0, tickets=28)
        self.assertIsNone(runner.action_reason(state, claim))
        runner.record_claim(state, claim)
        resumed = json.loads(json.dumps(state))
        self.assertIsNotNone(runner.action_reason(resumed, claim))
        self.assertFalse(runner.apply_observation(resumed, view("handbook", tickets=28), BOOK))
        self.assertTrue(runner.apply_observation(resumed, view("inventory", tickets=33), BOOK))
        self.assertEqual(resumed["claim_log"][0]["evidence"], "balance_delta")
        self.assertIsNotNone(runner.action_reason(resumed, claim))

    def test_wrong_receipt_and_spending_do_not_advance(self):
        state = runner.fresh_state(BOOK)
        state["current_stage_id"] = "claim_first_reward"
        runner.record_claim(state, view("handbook", claim_id="handbook-1", gain_tickets=5))
        self.assertFalse(runner.apply_observation(state, view("receipt", gain_tickets=1), BOOK))
        self.assertIsNotNone(runner.action_reason(
            state, view("courtyard", "navigate", label="购买体力")
        ))
        self.assertTrue(runner.apply_observation(state, view("receipt", gain_tickets=5), BOOK))

    def test_reserve_requires_both_targets(self):
        state = runner.fresh_state(BOOK)
        state["current_stage_id"] = "repeat_leveling_and_saving"
        self.assertFalse(runner.apply_observation(
            state, view("inventory", jade=7000, tickets=30, level=39), BOOK
        ))
        self.assertFalse(runner.apply_observation(
            state, view("inventory", tickets=29, level=40), BOOK
        ))
        self.assertTrue(runner.apply_observation(state, view("inventory", tickets=30), BOOK))
        self.assertEqual(state["current_stage_id"], "prepared")

    def test_rejected_click_releases_pending_claim(self):
        class Window:
            def capture(self):
                return b"frame", "region"

            def click(self, region, x, y):
                return False

        state = runner.fresh_state(BOOK)
        state["current_stage_id"] = "claim_first_reward"
        claim = view("handbook", "claim_free", label="领取", claim_id="handbook-1",
                     gain_tickets=5, x=120, y=230)
        with tempfile.TemporaryDirectory() as directory:
            args = argparse.Namespace(apply=True, through_reserve=False, max_steps=1,
                                      state=Path(directory) / "progress.json")
            with patch.object(runner, "get_observation", return_value=claim), redirect_stdout(io.StringIO()):
                self.assertEqual(runner.run_window(args, BOOK, state, Window()), 2)
            self.assertIsNone(runner.read_json(args.state)["pending_claim"])
            self.assertEqual(state["claim_log"], [])

    def test_guard_rejects_invalid_click_and_summoning(self):
        with self.assertRaises(ValueError):
            runner.parse_output(json.dumps(view("handbook", "navigate", label="前往", x=1000, y=9)))
        state = runner.fresh_state(BOOK)
        self.assertIsNotNone(runner.action_reason(
            state, view("tutorial", "navigate", label="勾玉召唤")
        ))


class ReplayTest(unittest.TestCase):
    def test_real_images_reach_compatible_endpoint_and_rubric_runs(self):
        cases = runner.read_json(runner.ROOT / "replay_cases.json")
        images = {}
        for case in cases:
            self.assertIn(case["source"], BOOK["sources"])
            image = (runner.ROOT / case["file"]).read_bytes()
            self.assertTrue(image.startswith(b"\xff\xd8\xff"))
            images[image] = case

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                self.server.requests += 1
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                encoded = payload["messages"][1]["content"][1]["image_url"]["url"].split(",", 1)[1]
                case = images[base64.b64decode(encoded)]
                result = view("inventory") | case["expected"]
                if "label_contains" in case:
                    result["label"] = case["label_contains"]
                    bounds = case.get("bounds", [0, 0, 999, 999])
                    result["x"] = (bounds[0] + bounds[2]) // 2
                    result["y"] = (bounds[1] + bounds[3]) // 2
                response = json.dumps({"choices": [{"message": {"content": json.dumps(result)}}]})
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(response.encode())

            def log_message(self, *_):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            server.requests = 0
            worker = threading.Thread(target=server.serve_forever)
            worker.start()
            try:
                output = io.StringIO()
                args = argparse.Namespace(api=f"http://127.0.0.1:{server.server_port}/v1",
                                          model=runner.DEFAULT_MODEL, timeout=2)
                with redirect_stdout(output):
                    self.assertEqual(runner.replay(args), 0)
                self.assertEqual(server.requests, len(cases))
                self.assertTrue(output.getvalue().endswith("8/8\n"))
            finally:
                server.shutdown()
                worker.join()


if __name__ == "__main__":
    unittest.main()
