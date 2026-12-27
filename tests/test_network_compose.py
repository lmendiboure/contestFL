from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import tools.network as network


class NetworkComposeTests(unittest.TestCase):
    def test_compose_separates_control_and_p2p_networks(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "compose.yml"
            with patch.object(network, "COMPOSE", output):
                network.generate_compose(4)
            text = output.read_text(encoding="utf-8")
        self.assertIn("name: contestfl-control-net", text)
        self.assertIn("name: contestfl-p2p-net", text)
        self.assertIn("networks: [control]", text)
        self.assertIn("ipv4_address: 172.31.0.11", text)
        self.assertIn("ipv4_address: 172.30.0.11", text)
        self.assertNotIn("PUMBA", text.upper())
        self.assertIn("RPC_URL: http://node1:8545", text)
        self.assertNotIn("--rpc-http-cors-origins=*", text)
        published = [line.strip() for line in text.splitlines() if line.startswith('      - "')]
        self.assertEqual(len(published), 12)
        for port in published:
            self.assertTrue(port.startswith('- "127.0.0.1:'), port)
        self.assertIn('- "127.0.0.1:8545:8545"', published)


if __name__ == "__main__":
    unittest.main()
