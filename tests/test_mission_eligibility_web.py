import unittest

from tests.node_flow import NodeFlow

FLOW = NodeFlow(
    r"""
const assert = require('node:assert/strict');
const {missionExclusion,isPlanetaryMission} = await import(pathToFileURL('web/lib/mission-eligibility.js'));
assert.equal(isPlanetaryMission({destination_settlement:'Base'}), true);
assert.equal(isPlanetaryMission({destination_station:'Port',destination_settlement:'Base'}), true);
assert.equal(isPlanetaryMission({destination_station:'Port'}), false);
assert.equal(isPlanetaryMission({destination_body:'Mars'}), false);
assert.equal(isPlanetaryMission({destination_settlement:'  '}), false);
assert.match(missionExclusion({mission_id:1}), /Destination system unavailable/);
assert.match(missionExclusion({destination_system:'Sol',destination_body:'Mars'}), /Body-only/);
assert.equal(missionExclusion({destination_system:'Sol'}), null);
assert.equal(missionExclusion({destination_system:'Sol',destination_settlement:'Base',destination_body:'Mars'}), null);
assert.equal(missionExclusion({destination_system:'Sol',route_exclusion_reason:'Battle: manual'}), 'Battle: manual');
""",
    module=True,
)


class MissionEligibilityTests(unittest.TestCase):
    def test_exclusion_reasons_preserve_system_and_settlement_support(self):
        FLOW.assert_passes(self)
