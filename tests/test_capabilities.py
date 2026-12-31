import sys
import tempfile
import unittest
from pathlib import Path


SOURCE_DIRECTORY = Path(__file__).parents[1] / 'src'
sys.path.insert(0, str(SOURCE_DIRECTORY))

from charge_sentinel_capabilities import (  # noqa: E402
    detect_chromeos,
    detect_linux,
    detect_macos,
    detect_windows,
)


class ChargeCapabilitiesTests(unittest.TestCase):
    def test_linux_ignores_a_battery_with_invalid_type_encoding(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            battery = root / 'BAT0'
            battery.mkdir()
            (battery / 'type').write_bytes(b'\xff')
            (battery / 'charge_control_start_threshold').write_text('20\n')
            (battery / 'charge_control_end_threshold').write_text('80\n')
            self.assertEqual(detect_linux(root, root / 'no-thinkpad-module').state, 'unsupported')

    def test_linux_handles_an_unreadable_or_invalid_power_supply_root(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory) / 'not-a-directory'
            root.write_text('not a directory', encoding='utf-8')

            capability = detect_linux(root, root / 'no-thinkpad-module')

        self.assertEqual(capability.state, 'unsupported')

    def test_linux_selects_the_first_supported_battery_by_name(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            for name in ('BAT1', 'BAT0'):
                battery = root / name
                battery.mkdir()
                (battery / 'type').write_text('Battery\n', encoding='utf-8')
                (battery / 'charge_control_start_threshold').write_text('20\n', encoding='utf-8')
                (battery / 'charge_control_end_threshold').write_text('95\n', encoding='utf-8')

            capability = detect_linux(root, root / 'no-thinkpad-module')

        self.assertEqual(capability.battery, 'BAT0')

    def test_linux_detects_standard_threshold_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            battery = root / 'BAT0'
            battery.mkdir()
            (battery / 'type').write_text('Battery\n', encoding='utf-8')
            (battery / 'charge_control_start_threshold').write_text('20\n', encoding='utf-8')
            (battery / 'charge_control_end_threshold').write_text('95\n', encoding='utf-8')
            (battery / 'charge_behaviour').write_text('[auto] inhibit-charge\n', encoding='utf-8')

            capability = detect_linux(root, root / 'no-thinkpad-module')

        self.assertEqual(capability.state, 'supported')
        self.assertEqual(capability.start_range.to_list(), [0, 99])
        self.assertIn('pause-charging', capability.actions)

    def test_linux_detects_pause_support_when_charging_is_already_paused(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            battery = root / 'BAT0'
            battery.mkdir()
            (battery / 'type').write_text('Battery\n', encoding='utf-8')
            (battery / 'charge_control_start_threshold').write_text('20\n', encoding='utf-8')
            (battery / 'charge_control_end_threshold').write_text('95\n', encoding='utf-8')
            (battery / 'charge_behaviour').write_text('auto [inhibit-charge]\n', encoding='utf-8')

            capability = detect_linux(root, root / 'no-thinkpad-module')

        self.assertIn('resume-automatic-charging', capability.actions)

    def test_dell_windows_requires_an_adapter_even_when_the_vendor_tool_is_present(self):
        capability = detect_windows('Dell Inc.', r'C:\\Program Files\\Dell\\cctk.exe')
        self.assertEqual(capability.state, 'requires-vendor-adapter')
        self.assertIsNone(capability.start_range)
        self.assertEqual(capability.actions, ())

    def test_windows_lenovo_requires_a_dedicated_automation_adapter(self):
        capability = detect_windows('LENOVO')
        self.assertEqual(capability.state, 'requires-vendor-adapter')
        self.assertIsNone(capability.start_range)

    def test_apple_silicon_macos_uses_native_stop_only_limit(self):
        capability = detect_macos('26.4', 'arm64')
        self.assertEqual(capability.state, 'native-only')
        self.assertIsNone(capability.start_range)
        self.assertEqual(capability.end_range.to_list(), [80, 100])

    def test_chromeos_uses_native_eighty_percent_limit(self):
        capability = detect_chromeos()
        self.assertEqual(capability.state, 'native-only')
        self.assertEqual(capability.end_range.to_list(), [80, 80])
