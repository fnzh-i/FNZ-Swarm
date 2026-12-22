import unittest
from scripts.native_probe import profiles_in_prompt, native_tool_metadata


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

    def test_descriptors_do_not_prove_capacity_or_entitlement(self):
        data = {'tools': [{'name': 'spawn_agent', 'parameters': {'properties': {
            'model': {}, 'reasoning_effort': {}, 'agent_type': {}}}},
            {'name': 'close_agent', 'parameters': {'properties': {'id': {}}}}]}
        observed = native_tool_metadata(data)
        self.assertTrue(observed['worker_model_parameter_visible'])
        self.assertTrue(observed['worker_effort_parameter_visible'])
        self.assertIn('close_agent', observed['native_tool_descriptors'])
        self.assertIsNone(observed['native_worker_capacity'])
        self.assertIsNone(observed['model_entitlement'])
        self.assertFalse(observed['actual_lifecycle_verified'])

    def test_text_is_not_a_native_tool_descriptor(self):
        self.assertEqual(native_tool_metadata({'text': 'spawn_agent model reasoning_effort'})['native_tool_descriptors'], {})

    def test_exec_cell_wait_is_not_native_worker_status(self):
        data = {'tools':[{'name':'wait','parameters':{'properties':{'cell_id':{},'terminate':{}}}}]}
        self.assertNotIn('wait', native_tool_metadata(data)['native_tool_descriptors'])
