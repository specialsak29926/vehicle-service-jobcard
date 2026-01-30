"""Seed issue categories and standard issues

Revision ID: 20240126_000002
Revises: 20240126_000001
Create Date: 2024-01-26 00:00:02

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import uuid

# revision identifiers, used by Alembic.
revision: str = '20240126_000002'
down_revision: Union[str, None] = '20240126_000001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Category UUIDs (fixed for reference)
CAT_ENGINE = str(uuid.UUID('10000000-0000-0000-0000-000000000001'))
CAT_BRAKES = str(uuid.UUID('10000000-0000-0000-0000-000000000002'))
CAT_TRANSMISSION = str(uuid.UUID('10000000-0000-0000-0000-000000000003'))
CAT_SUSPENSION = str(uuid.UUID('10000000-0000-0000-0000-000000000004'))
CAT_ELECTRICAL = str(uuid.UUID('10000000-0000-0000-0000-000000000005'))
CAT_AC = str(uuid.UUID('10000000-0000-0000-0000-000000000006'))
CAT_BODY = str(uuid.UUID('10000000-0000-0000-0000-000000000007'))
CAT_TYRES = str(uuid.UUID('10000000-0000-0000-0000-000000000008'))
CAT_OTHER = str(uuid.UUID('10000000-0000-0000-0000-000000000099'))


def upgrade() -> None:
    # Insert issue categories
    op.execute(f"""
        INSERT INTO issue_categories (id, name, description, display_order, is_active) VALUES
        ('{CAT_ENGINE}', 'Engine', 'Engine related issues', 1, true),
        ('{CAT_BRAKES}', 'Brakes', 'Brake system issues', 2, true),
        ('{CAT_TRANSMISSION}', 'Transmission', 'Gearbox and clutch issues', 3, true),
        ('{CAT_SUSPENSION}', 'Suspension & Steering', 'Suspension and steering issues', 4, true),
        ('{CAT_ELECTRICAL}', 'Electrical', 'Electrical system issues', 5, true),
        ('{CAT_AC}', 'AC & Heating', 'Air conditioning and heating', 6, true),
        ('{CAT_BODY}', 'Body & Interior', 'Body panels and interior issues', 7, true),
        ('{CAT_TYRES}', 'Tyres & Wheels', 'Tyre and wheel issues', 8, true),
        ('{CAT_OTHER}', 'Other', 'Uncategorized issues', 99, true)
    """)

    # Insert standard issues for Engine category
    op.execute(f"""
        INSERT INTO standard_issues (id, category_id, code, name, description, keywords, is_active) VALUES
        ('{uuid.uuid4()}', '{CAT_ENGINE}', 'ENG001', 'Engine noise/knocking', 'Unusual noise from engine', ARRAY['noise', 'knocking', 'awaaz', 'sound', 'khat khat'], true),
        ('{uuid.uuid4()}', '{CAT_ENGINE}', 'ENG002', 'Engine overheating', 'Engine temperature too high', ARRAY['overheating', 'garam', 'hot', 'temperature', 'heat'], true),
        ('{uuid.uuid4()}', '{CAT_ENGINE}', 'ENG003', 'Engine misfiring', 'Engine misfiring or rough idle', ARRAY['misfire', 'rough', 'idle', 'vibration', 'shaking'], true),
        ('{uuid.uuid4()}', '{CAT_ENGINE}', 'ENG004', 'Starting problem', 'Difficulty starting the engine', ARRAY['start', 'crank', 'shuru', 'ignition', 'not starting'], true),
        ('{uuid.uuid4()}', '{CAT_ENGINE}', 'ENG005', 'Power loss', 'Loss of engine power', ARRAY['power', 'pickup', 'acceleration', 'slow', 'kam power'], true),
        ('{uuid.uuid4()}', '{CAT_ENGINE}', 'ENG006', 'Excessive smoke', 'Smoke from exhaust', ARRAY['smoke', 'dhuaan', 'exhaust', 'emission', 'black smoke', 'white smoke'], true),
        ('{uuid.uuid4()}', '{CAT_ENGINE}', 'ENG007', 'Oil leak', 'Engine oil leaking', ARRAY['oil', 'leak', 'tel', 'leakage', 'dripping'], true),
        ('{uuid.uuid4()}', '{CAT_ENGINE}', 'ENG008', 'Check engine light', 'Check engine warning light on', ARRAY['check engine', 'warning', 'light', 'indicator', 'dashboard'], true)
    """)

    # Insert standard issues for Brakes category
    op.execute(f"""
        INSERT INTO standard_issues (id, category_id, code, name, description, keywords, is_active) VALUES
        ('{uuid.uuid4()}', '{CAT_BRAKES}', 'BRK001', 'Brake noise', 'Squeaking or grinding noise when braking', ARRAY['brake', 'noise', 'squeak', 'grinding', 'awaaz', 'chichiyaana'], true),
        ('{uuid.uuid4()}', '{CAT_BRAKES}', 'BRK002', 'Soft brake pedal', 'Brake pedal feels soft or spongy', ARRAY['soft', 'spongy', 'pedal', 'loose', 'naram'], true),
        ('{uuid.uuid4()}', '{CAT_BRAKES}', 'BRK003', 'Brake pulling', 'Vehicle pulls to one side when braking', ARRAY['pull', 'side', 'uneven', 'drift', 'ek taraf'], true),
        ('{uuid.uuid4()}', '{CAT_BRAKES}', 'BRK004', 'Brake warning light', 'Brake warning light on dashboard', ARRAY['light', 'warning', 'indicator', 'dashboard', 'brake light'], true),
        ('{uuid.uuid4()}', '{CAT_BRAKES}', 'BRK005', 'Handbrake not holding', 'Parking brake not holding vehicle', ARRAY['handbrake', 'parking', 'hold', 'slip', 'hand brake'], true),
        ('{uuid.uuid4()}', '{CAT_BRAKES}', 'BRK006', 'Brake vibration', 'Vibration felt when braking', ARRAY['vibration', 'shaking', 'judder', 'pulsation', 'kaanpna'], true),
        ('{uuid.uuid4()}', '{CAT_BRAKES}', 'BRK007', 'Brake fluid leak', 'Brake fluid leaking', ARRAY['fluid', 'leak', 'oil', 'brake oil', 'leakage'], true)
    """)

    # Insert standard issues for Transmission category
    op.execute(f"""
        INSERT INTO standard_issues (id, category_id, code, name, description, keywords, is_active) VALUES
        ('{uuid.uuid4()}', '{CAT_TRANSMISSION}', 'TRN001', 'Gear shifting problem', 'Difficulty in shifting gears', ARRAY['gear', 'shift', 'shifting', 'hard', 'stuck', 'gear nahi lag raha'], true),
        ('{uuid.uuid4()}', '{CAT_TRANSMISSION}', 'TRN002', 'Clutch slipping', 'Clutch not engaging properly', ARRAY['clutch', 'slip', 'slipping', 'not engaging', 'clutch slip'], true),
        ('{uuid.uuid4()}', '{CAT_TRANSMISSION}', 'TRN003', 'Clutch noise', 'Noise when pressing clutch', ARRAY['clutch', 'noise', 'sound', 'squeak', 'clutch awaaz'], true),
        ('{uuid.uuid4()}', '{CAT_TRANSMISSION}', 'TRN004', 'Transmission noise', 'Unusual noise from gearbox', ARRAY['transmission', 'gearbox', 'noise', 'whining', 'gear noise'], true),
        ('{uuid.uuid4()}', '{CAT_TRANSMISSION}', 'TRN005', 'Gear popping out', 'Gear disengages on its own', ARRAY['pop', 'disengage', 'gear out', 'nikal jaana'], true)
    """)

    # Insert standard issues for Suspension & Steering category
    op.execute(f"""
        INSERT INTO standard_issues (id, category_id, code, name, description, keywords, is_active) VALUES
        ('{uuid.uuid4()}', '{CAT_SUSPENSION}', 'SUS001', 'Steering vibration', 'Vibration in steering wheel', ARRAY['steering', 'vibration', 'shake', 'shaking', 'kaanpna'], true),
        ('{uuid.uuid4()}', '{CAT_SUSPENSION}', 'SUS002', 'Steering noise', 'Noise when turning steering', ARRAY['steering', 'noise', 'sound', 'turning', 'ghoomte waqt'], true),
        ('{uuid.uuid4()}', '{CAT_SUSPENSION}', 'SUS003', 'Vehicle pulling to side', 'Car drifts to one side', ARRAY['pull', 'drift', 'side', 'alignment', 'ek taraf'], true),
        ('{uuid.uuid4()}', '{CAT_SUSPENSION}', 'SUS004', 'Bumpy ride', 'Harsh or bumpy ride quality', ARRAY['bumpy', 'harsh', 'rough', 'uncomfortable', 'jhatke'], true),
        ('{uuid.uuid4()}', '{CAT_SUSPENSION}', 'SUS005', 'Suspension noise', 'Noise from suspension', ARRAY['suspension', 'noise', 'clunk', 'rattle', 'thud', 'dhadak'], true),
        ('{uuid.uuid4()}', '{CAT_SUSPENSION}', 'SUS006', 'Power steering hard', 'Heavy/hard power steering', ARRAY['power steering', 'hard', 'heavy', 'stiff', 'bhaari'], true),
        ('{uuid.uuid4()}', '{CAT_SUSPENSION}', 'SUS007', 'Wheel alignment needed', 'Vehicle needs wheel alignment', ARRAY['alignment', 'wheel', 'balancing', 'tracking'], true)
    """)

    # Insert standard issues for Electrical category
    op.execute(f"""
        INSERT INTO standard_issues (id, category_id, code, name, description, keywords, is_active) VALUES
        ('{uuid.uuid4()}', '{CAT_ELECTRICAL}', 'ELE001', 'Battery issue', 'Battery draining or not charging', ARRAY['battery', 'charging', 'drain', 'dead', 'battery down'], true),
        ('{uuid.uuid4()}', '{CAT_ELECTRICAL}', 'ELE002', 'Lights not working', 'Headlights or other lights not working', ARRAY['light', 'headlight', 'bulb', 'not working', 'dim'], true),
        ('{uuid.uuid4()}', '{CAT_ELECTRICAL}', 'ELE003', 'Power window problem', 'Electric window not working', ARRAY['window', 'power window', 'stuck', 'not working', 'khidki'], true),
        ('{uuid.uuid4()}', '{CAT_ELECTRICAL}', 'ELE004', 'Central locking issue', 'Door locks not working', ARRAY['lock', 'central locking', 'door', 'remote', 'taala'], true),
        ('{uuid.uuid4()}', '{CAT_ELECTRICAL}', 'ELE005', 'Wiper problem', 'Windshield wipers not working', ARRAY['wiper', 'windshield', 'not working', 'slow'], true),
        ('{uuid.uuid4()}', '{CAT_ELECTRICAL}', 'ELE006', 'Horn not working', 'Car horn not functioning', ARRAY['horn', 'not working', 'sound', 'awaaz nahi'], true),
        ('{uuid.uuid4()}', '{CAT_ELECTRICAL}', 'ELE007', 'Music system problem', 'Audio system issues', ARRAY['music', 'audio', 'stereo', 'speaker', 'radio'], true)
    """)

    # Insert standard issues for AC & Heating category
    op.execute(f"""
        INSERT INTO standard_issues (id, category_id, code, name, description, keywords, is_active) VALUES
        ('{uuid.uuid4()}', '{CAT_AC}', 'AC001', 'AC not cooling', 'Air conditioning not cooling properly', ARRAY['ac', 'cooling', 'thanda', 'cold', 'warm', 'ac nahi chal raha'], true),
        ('{uuid.uuid4()}', '{CAT_AC}', 'AC002', 'AC noise', 'Unusual noise from AC system', ARRAY['ac', 'noise', 'sound', 'compressor', 'ac awaaz'], true),
        ('{uuid.uuid4()}', '{CAT_AC}', 'AC003', 'AC smell', 'Bad smell from AC vents', ARRAY['smell', 'odor', 'badbu', 'vent', 'ac smell'], true),
        ('{uuid.uuid4()}', '{CAT_AC}', 'AC004', 'Heater not working', 'Heater not producing warm air', ARRAY['heater', 'warm', 'hot', 'winter', 'garam hawa'], true),
        ('{uuid.uuid4()}', '{CAT_AC}', 'AC005', 'AC gas leak', 'AC refrigerant leaking', ARRAY['gas', 'leak', 'refrigerant', 'ac gas', 'cooling gas'], true),
        ('{uuid.uuid4()}', '{CAT_AC}', 'AC006', 'Blower not working', 'AC blower fan not working', ARRAY['blower', 'fan', 'not working', 'hawa nahi'], true)
    """)

    # Insert standard issues for Body & Interior category
    op.execute(f"""
        INSERT INTO standard_issues (id, category_id, code, name, description, keywords, is_active) VALUES
        ('{uuid.uuid4()}', '{CAT_BODY}', 'BOD001', 'Door problem', 'Door not closing/opening properly', ARRAY['door', 'closing', 'opening', 'stuck', 'darwaza'], true),
        ('{uuid.uuid4()}', '{CAT_BODY}', 'BOD002', 'Window problem', 'Window glass or regulator issue', ARRAY['window', 'glass', 'regulator', 'stuck', 'khidki'], true),
        ('{uuid.uuid4()}', '{CAT_BODY}', 'BOD003', 'Seat adjustment issue', 'Seat not adjusting properly', ARRAY['seat', 'adjust', 'stuck', 'not moving', 'seat problem'], true),
        ('{uuid.uuid4()}', '{CAT_BODY}', 'BOD004', 'Dashboard warning lights', 'Multiple warning lights on', ARRAY['dashboard', 'warning', 'light', 'indicator', 'meter'], true),
        ('{uuid.uuid4()}', '{CAT_BODY}', 'BOD005', 'Interior noise', 'Rattling or noise from interior', ARRAY['interior', 'noise', 'rattle', 'squeak', 'andar se awaaz'], true),
        ('{uuid.uuid4()}', '{CAT_BODY}', 'BOD006', 'Boot/Trunk problem', 'Boot lid or lock issue', ARRAY['boot', 'trunk', 'diggi', 'lock', 'not opening'], true),
        ('{uuid.uuid4()}', '{CAT_BODY}', 'BOD007', 'Mirror problem', 'Side mirror or rear view mirror issue', ARRAY['mirror', 'side mirror', 'rear view', 'sheeshe'], true)
    """)

    # Insert standard issues for Tyres & Wheels category
    op.execute(f"""
        INSERT INTO standard_issues (id, category_id, code, name, description, keywords, is_active) VALUES
        ('{uuid.uuid4()}', '{CAT_TYRES}', 'TYR001', 'Tyre wear', 'Uneven or excessive tyre wear', ARRAY['tyre', 'wear', 'bald', 'ghis gaya', 'worn'], true),
        ('{uuid.uuid4()}', '{CAT_TYRES}', 'TYR002', 'Wheel alignment needed', 'Vehicle needs alignment', ARRAY['alignment', 'wheel', 'tracking', 'sidha nahi'], true),
        ('{uuid.uuid4()}', '{CAT_TYRES}', 'TYR003', 'Wheel balancing needed', 'Wheels need balancing', ARRAY['balancing', 'wheel', 'vibration', 'balance'], true),
        ('{uuid.uuid4()}', '{CAT_TYRES}', 'TYR004', 'Puncture/damage', 'Tyre puncture or damage', ARRAY['puncture', 'flat', 'damage', 'hawa nikal gayi', 'patka'], true),
        ('{uuid.uuid4()}', '{CAT_TYRES}', 'TYR005', 'Tyre pressure issue', 'Low or high tyre pressure', ARRAY['pressure', 'tyre pressure', 'hawa', 'air'], true),
        ('{uuid.uuid4()}', '{CAT_TYRES}', 'TYR006', 'Wheel noise', 'Noise from wheel area', ARRAY['wheel', 'noise', 'bearing', 'hub', 'tyre noise'], true)
    """)

    # Insert standard issues for Other category
    op.execute(f"""
        INSERT INTO standard_issues (id, category_id, code, name, description, keywords, is_active) VALUES
        ('{uuid.uuid4()}', '{CAT_OTHER}', 'OTH001', 'Other issue', 'Issue not matching standard categories', ARRAY['other', 'misc', 'general', 'aur', 'baaki'], true),
        ('{uuid.uuid4()}', '{CAT_OTHER}', 'OTH002', 'General service', 'Regular service/maintenance', ARRAY['service', 'maintenance', 'regular', 'servicing'], true),
        ('{uuid.uuid4()}', '{CAT_OTHER}', 'OTH003', 'Water leak', 'Water leaking into cabin', ARRAY['water', 'leak', 'rain', 'paani', 'wet'], true),
        ('{uuid.uuid4()}', '{CAT_OTHER}', 'OTH004', 'Fuel issue', 'Fuel related problems', ARRAY['fuel', 'petrol', 'diesel', 'mileage', 'tel'], true)
    """)


def downgrade() -> None:
    op.execute("DELETE FROM standard_issues")
    op.execute("DELETE FROM issue_categories")
