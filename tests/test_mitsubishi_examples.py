"""FX3U acceptance must use both the reopened editor export and saved-file inspection."""
import json
from pathlib import Path

import pytest

from examples.mitsubishi.verify import verify
from examples.teaching_cases import request_for


ROOT = Path(__file__).resolve().parents[1] / 'examples' / 'mitsubishi'


@pytest.fixture(params=['01-digital-interlock', '02-digital-start-stop', '07-traffic-light'])
def example(request):
    folder = ROOT / request.param
    return folder, json.loads((folder / 'native' / 'readback.json').read_text(encoding='utf-8'))


def test_saved_main_matches_reopened_export_and_generated_device_labels(example):
    folder, snapshot = example
    request = json.loads((folder / 'request.json').read_text(encoding='utf-8'))
    assert request == request_for('mitsubishi', int(folder.name[:2]))
    verify(folder, snapshot)


def test_changed_timer_on_continuation_row_is_detected(example):
    folder, snapshot = example
    timer = next(item for net in snapshot['networks'] for item in net['raw_instructions']
                 if item['op'] == 'OUT' and item['args'][0] == 'T0')
    timer['args'][1] = 'K1'
    with pytest.raises(ValueError, match='instruction'):
        verify(folder, snapshot)


def test_import_that_silently_dropped_comments_is_detected(example):
    folder, snapshot = example
    snapshot['device_comments'] = {}
    with pytest.raises(ValueError, match='comments'):
        verify(folder, snapshot)


def test_incomplete_parse_cannot_pass_even_with_matching_instructions(example):
    folder, snapshot = example
    snapshot['coverage']['parsed_network_count'] -= 1
    with pytest.raises(ValueError, match='incomplete'):
        verify(folder, snapshot)
