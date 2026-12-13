import unittest
from scripts.native_probe import profiles_in_prompt


class NativeProbeTests(unittest.TestCase):
    def test_skill_metadata_does_not_establish_profile_discovery(self):
        prompt = [{'content':[{'text':'fnz-forge: skill metadata\nfnz-probe: skill metadata'}]}]
        self.assertEqual(profiles_in_prompt(prompt,['fnz-forge','fnz-probe']),[])

    def test_only_native_spawn_role_descriptor_counts(self):
        prompt = [{'tools':[{'name':'spawn_agent','parameters':{'properties':{'agent_type':{
            'description':'Available roles:\nfnz-forge: {\nBackend\n}\nfnz-probe: {\nQA\n}'}}}}]}]
        self.assertEqual(profiles_in_prompt(prompt,['fnz-forge','fnz-probe']),['fnz-forge','fnz-probe'])

    def test_unrelated_tool_descriptor_does_not_count(self):
        prompt = [{'name':'some_tool','parameters':{'properties':{'agent_type':{
            'description':'fnz-forge: {\nBackend\n}'}}}}]
        self.assertEqual(profiles_in_prompt(prompt,['fnz-forge']),[])
