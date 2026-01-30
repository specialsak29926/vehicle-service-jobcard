"""Seed service options data for structured job cards

Revision ID: b2c3d4e5f6g7
Revises: a1b2c3d4e5f6
Create Date: 2026-01-28 14:30:00.000000

"""
from typing import Sequence, Union
import uuid
import json

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "b2c3d4e5f6g7"
down_revision: Union[str, None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ==========================================================================
    # MAINTENANCE OPTIONS (System defaults - tenant_id = NULL)
    # ==========================================================================
    maintenance_options = [
        {
            "id": "tune_up",
            "name": "Tune-Up",
            "name_hindi": "ट्यून-अप",
            "description": "Engine tune-up and performance optimization",
            "keywords": ["tune up", "tuning", "ट्यून-अप", "tune", "performance"],
            "display_order": 1,
            "requires_specify": False,
        },
        {
            "id": "wheel_alignment",
            "name": "Wheel Alignment",
            "name_hindi": "व्हील अलाइनमेंट",
            "description": "Wheel alignment and balancing service",
            "keywords": ["alignment", "wheel alignment", "अलाइनमेंट", "teda", "टेढ़ा", "straight"],
            "display_order": 2,
            "requires_specify": False,
        },
        {
            "id": "tyre_change_balancing",
            "name": "Tyre Change/Balancing",
            "name_hindi": "टायर बदलना/बैलेंसिंग",
            "description": "Tyre replacement and wheel balancing",
            "keywords": ["tyre", "tire", "balancing", "टायर", "puncture", "पंचर", "replace"],
            "display_order": 3,
            "requires_specify": False,
        },
        {
            "id": "oil_change",
            "name": "Oil Change",
            "name_hindi": "ऑयल बदलना",
            "description": "Engine oil and filter change",
            "keywords": ["oil", "oil change", "तेल", "ऑयल", "lubricant"],
            "display_order": 4,
            "requires_specify": False,
        },
        {
            "id": "filter_replacement",
            "name": "Filter Replacement",
            "name_hindi": "फ़िल्टर बदलना",
            "description": "Air filter, fuel filter, or cabin filter replacement",
            "keywords": ["filter", "air filter", "fuel filter", "फ़िल्टर", "cabin filter"],
            "display_order": 5,
            "requires_specify": False,
        },
        {
            "id": "other_maintenance",
            "name": "Other Maintenance",
            "name_hindi": "अन्य रखरखाव",
            "description": "Other maintenance services not listed above",
            "keywords": [],
            "display_order": 99,
            "requires_specify": True,
        },
    ]

    for opt in maintenance_options:
        keywords_json = json.dumps(opt["keywords"])
        op.execute(
            sa.text(f"""
                INSERT INTO maintenance_options (id, tenant_id, name, name_hindi, description, keywords, display_order, requires_specify)
                VALUES (:id, NULL, :name, :name_hindi, :description, '{keywords_json}'::jsonb, :display_order, :requires_specify)
            """).bindparams(
                id=opt["id"],
                name=opt["name"],
                name_hindi=opt["name_hindi"],
                description=opt["description"],
                display_order=opt["display_order"],
                requires_specify=opt["requires_specify"],
            )
        )

    # ==========================================================================
    # REPAIR OPTIONS (System defaults with Hinglish keywords for AI matching)
    # ==========================================================================
    repair_options = [
        {
            "id": "brakes",
            "name": "Brakes",
            "name_hindi": "ब्रेक्स",
            "description": "Brake system inspection and repair",
            "keywords": [
                "brake", "brakes", "ब्रेक", "awaaz", "आवाज़", "noise", "squeak",
                "rukna", "रुकना", "stop", "pad", "disc", "रगड़", "ragad"
            ],
            "display_order": 1,
            "requires_specify": False,
        },
        {
            "id": "ac_cooling",
            "name": "AC/Cooling",
            "name_hindi": "एसी/कूलिंग",
            "description": "Air conditioning and cooling system",
            "keywords": [
                "ac", "AC", "एसी", "thanda", "ठंडा", "cooling", "कूलिंग",
                "garam", "गर्म", "hot", "hawa", "हवा", "air", "compressor"
            ],
            "display_order": 2,
            "requires_specify": False,
        },
        {
            "id": "suspension",
            "name": "Suspension",
            "name_hindi": "सस्पेंशन",
            "description": "Suspension and shock absorber repair",
            "keywords": [
                "suspension", "सस्पेंशन", "dhakka", "धक्का", "bump", "jhatka",
                "झटका", "shock", "शॉक", "absorber", "bouncing", "rough"
            ],
            "display_order": 3,
            "requires_specify": False,
        },
        {
            "id": "engine_repair",
            "name": "Engine Repair",
            "name_hindi": "इंजन रिपेयर",
            "description": "Engine related repairs",
            "keywords": [
                "engine", "इंजन", "start nahi", "स्टार्ट नहीं", "khat khat",
                "खटखट", "misfire", "power", "pickup", "पिकअप", "smoke", "धुआं"
            ],
            "display_order": 4,
            "requires_specify": False,
        },
        {
            "id": "transmission",
            "name": "Transmission Repair",
            "name_hindi": "ट्रांसमिशन रिपेयर",
            "description": "Gearbox and transmission repairs",
            "keywords": [
                "gear", "गियर", "clutch", "क्लच", "transmission", "ट्रांसमिशन",
                "shift", "lagana", "लगाना", "slip", "grinding"
            ],
            "display_order": 5,
            "requires_specify": False,
        },
        {
            "id": "electrical",
            "name": "Electrical",
            "name_hindi": "इलेक्ट्रिकल",
            "description": "Electrical system and wiring repairs",
            "keywords": [
                "electrical", "इलेक्ट्रिकल", "light", "लाइट", "bijli", "बिजली",
                "wire", "wiring", "fuse", "फ्यूज", "short", "indicator"
            ],
            "display_order": 6,
            "requires_specify": False,
        },
        {
            "id": "battery",
            "name": "Battery",
            "name_hindi": "बैटरी",
            "description": "Battery replacement and charging issues",
            "keywords": [
                "battery", "बैटरी", "start", "स्टार्ट", "charge", "चार्ज",
                "dead", "down", "weak"
            ],
            "display_order": 7,
            "requires_specify": False,
        },
        {
            "id": "muffler_exhaust",
            "name": "Muffler/Exhaust",
            "name_hindi": "मफलर/एग्जॉस्ट",
            "description": "Exhaust system and silencer repairs",
            "keywords": [
                "silencer", "साइलेंसर", "exhaust", "एग्जॉस्ट", "muffler", "मफलर",
                "dhuan", "धुआं", "smoke", "loud", "noise", "awaaz"
            ],
            "display_order": 8,
            "requires_specify": False,
        },
        {
            "id": "body_accident",
            "name": "Body/Accident Repair",
            "name_hindi": "बॉडी/एक्सीडेंट रिपेयर",
            "description": "Body work and accident damage repairs",
            "keywords": [
                "body", "बॉडी", "dent", "डेंट", "accident", "एक्सीडेंट",
                "paint", "पेंट", "scratch", "खरोंच", "damage", "टक्कर"
            ],
            "display_order": 9,
            "requires_specify": False,
        },
        {
            "id": "steering",
            "name": "Steering",
            "name_hindi": "स्टीयरिंग",
            "description": "Steering system and power steering repairs",
            "keywords": [
                "steering", "स्टीयरिंग", "power steering", "heavy", "भारी",
                "tight", "loose", "vibration", "कांपना", "wheel"
            ],
            "display_order": 10,
            "requires_specify": False,
        },
        {
            "id": "other_repair",
            "name": "Other Repair",
            "name_hindi": "अन्य रिपेयर",
            "description": "Other repairs not listed above",
            "keywords": [],
            "display_order": 99,
            "requires_specify": True,
        },
    ]

    for opt in repair_options:
        keywords_json = json.dumps(opt["keywords"])
        op.execute(
            sa.text(f"""
                INSERT INTO repair_options (id, tenant_id, name, name_hindi, description, keywords, display_order, requires_specify)
                VALUES (:id, NULL, :name, :name_hindi, :description, '{keywords_json}'::jsonb, :display_order, :requires_specify)
            """).bindparams(
                id=opt["id"],
                name=opt["name"],
                name_hindi=opt["name_hindi"],
                description=opt["description"],
                display_order=opt["display_order"],
                requires_specify=opt["requires_specify"],
            )
        )

    # ==========================================================================
    # SERVICE TYPE RULES (Auto-suggest based on service history)
    # ==========================================================================
    service_type_rules = [
        {
            "service_count_min": 0,
            "service_count_max": 0,
            "suggested_service_type": "free_service_1",
            "priority": 100,
        },
        {
            "service_count_min": 1,
            "service_count_max": 1,
            "suggested_service_type": "free_service_2",
            "priority": 90,
        },
        {
            "service_count_min": 2,
            "service_count_max": 2,
            "suggested_service_type": "free_service_3",
            "priority": 80,
        },
        {
            "service_count_min": 3,
            "service_count_max": None,
            "suggested_service_type": "paid_service",
            "priority": 70,
        },
    ]

    for rule in service_type_rules:
        rule_id = str(uuid.uuid4())
        op.execute(
            sa.text(f"""
                INSERT INTO service_type_rules (id, tenant_id, service_count_min, service_count_max, suggested_service_type, priority)
                VALUES ('{rule_id}'::uuid, NULL, :service_count_min, :service_count_max, :suggested_service_type, :priority)
            """).bindparams(
                service_count_min=rule["service_count_min"],
                service_count_max=rule["service_count_max"],
                suggested_service_type=rule["suggested_service_type"],
                priority=rule["priority"],
            )
        )

    # ==========================================================================
    # BRAND CHECKLISTS - MARUTI
    # ==========================================================================

    # Maruti Swift Checklist
    op.execute(
        sa.text("""
            INSERT INTO brand_checklists (id, tenant_id, brand, model, name, description, display_order, is_default)
            VALUES ('maruti_swift', NULL, 'Maruti', 'Swift', 'Maruti Swift Inspection Checklist',
                    'Comprehensive inspection checklist for Maruti Swift', 1, false)
        """)
    )

    # Maruti Baleno Checklist
    op.execute(
        sa.text("""
            INSERT INTO brand_checklists (id, tenant_id, brand, model, name, description, display_order, is_default)
            VALUES ('maruti_baleno', NULL, 'Maruti', 'Baleno', 'Maruti Baleno Inspection Checklist',
                    'Comprehensive inspection checklist for Maruti Baleno', 2, false)
        """)
    )

    # Maruti Dzire Checklist
    op.execute(
        sa.text("""
            INSERT INTO brand_checklists (id, tenant_id, brand, model, name, description, display_order, is_default)
            VALUES ('maruti_dzire', NULL, 'Maruti', 'Dzire', 'Maruti Dzire Inspection Checklist',
                    'Comprehensive inspection checklist for Maruti Dzire', 3, false)
        """)
    )

    # Maruti Ertiga Checklist
    op.execute(
        sa.text("""
            INSERT INTO brand_checklists (id, tenant_id, brand, model, name, description, display_order, is_default)
            VALUES ('maruti_ertiga', NULL, 'Maruti', 'Ertiga', 'Maruti Ertiga Inspection Checklist',
                    'Comprehensive inspection checklist for Maruti Ertiga MPV', 4, false)
        """)
    )

    # Maruti Generic Checklist (fallback for other Maruti models)
    op.execute(
        sa.text("""
            INSERT INTO brand_checklists (id, tenant_id, brand, model, name, description, display_order, is_default)
            VALUES ('maruti_generic', NULL, 'Maruti', NULL, 'Maruti Generic Inspection Checklist',
                    'Generic inspection checklist for all Maruti vehicles', 10, false)
        """)
    )

    # Default Generic Checklist (fallback for non-Maruti vehicles)
    op.execute(
        sa.text("""
            INSERT INTO brand_checklists (id, tenant_id, brand, model, name, description, display_order, is_default)
            VALUES ('default_generic', NULL, 'Generic', NULL, 'Default Vehicle Inspection Checklist',
                    'Generic inspection checklist for all vehicle brands', 100, true)
        """)
    )

    # ==========================================================================
    # CHECKLIST ITEMS - Common items used across all Maruti vehicles
    # ==========================================================================

    # Common checklist items for all vehicles
    common_checklist_items = [
        # BRAKES
        {"category": "brakes", "name": "Check brake pad thickness", "name_hindi": "ब्रेक पैड की मोटाई जांचें", "min_value": "3", "max_value": "12", "unit": "mm"},
        {"category": "brakes", "name": "Inspect brake rotors/discs", "name_hindi": "ब्रेक रोटर/डिस्क की जांच करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "brakes", "name": "Check brake fluid level", "name_hindi": "ब्रेक फ्लूइड लेवल जांचें", "min_value": "MIN", "max_value": "MAX", "unit": None},
        {"category": "brakes", "name": "Inspect brake lines for leaks", "name_hindi": "ब्रेक लाइन में लीकेज जांचें", "min_value": None, "max_value": None, "unit": None},
        {"category": "brakes", "name": "Test parking brake operation", "name_hindi": "पार्किंग ब्रेक टेस्ट करें", "min_value": None, "max_value": None, "unit": None},

        # AC/COOLING
        {"category": "ac_cooling", "name": "Check AC refrigerant level", "name_hindi": "एसी गैस लेवल जांचें", "min_value": None, "max_value": None, "unit": "psi"},
        {"category": "ac_cooling", "name": "Inspect AC compressor", "name_hindi": "एसी कंप्रेसर की जांच करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "ac_cooling", "name": "Check cabin air filter", "name_hindi": "केबिन एयर फ़िल्टर जांचें", "min_value": None, "max_value": None, "unit": None},
        {"category": "ac_cooling", "name": "Test AC vent temperature", "name_hindi": "एसी वेंट तापमान टेस्ट करें", "min_value": "4", "max_value": "10", "unit": "C"},
        {"category": "ac_cooling", "name": "Check coolant level", "name_hindi": "कूलेंट लेवल जांचें", "min_value": "MIN", "max_value": "MAX", "unit": None},
        {"category": "ac_cooling", "name": "Inspect radiator condition", "name_hindi": "रेडिएटर की स्थिति जांचें", "min_value": None, "max_value": None, "unit": None},

        # ENGINE
        {"category": "engine", "name": "Check engine oil level", "name_hindi": "इंजन ऑयल लेवल जांचें", "min_value": "MIN", "max_value": "MAX", "unit": None},
        {"category": "engine", "name": "Inspect air filter", "name_hindi": "एयर फ़िल्टर की जांच करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "engine", "name": "Check spark plugs", "name_hindi": "स्पार्क प्लग जांचें", "min_value": None, "max_value": None, "unit": None},
        {"category": "engine", "name": "Inspect drive belts", "name_hindi": "ड्राइव बेल्ट की जांच करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "engine", "name": "Check for oil leaks", "name_hindi": "ऑयल लीकेज जांचें", "min_value": None, "max_value": None, "unit": None},

        # SUSPENSION
        {"category": "suspension", "name": "Inspect shock absorbers", "name_hindi": "शॉक अब्जॉर्बर की जांच करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "suspension", "name": "Check suspension bushings", "name_hindi": "सस्पेंशन बुशिंग जांचें", "min_value": None, "max_value": None, "unit": None},
        {"category": "suspension", "name": "Inspect ball joints", "name_hindi": "बॉल जॉइंट की जांच करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "suspension", "name": "Check strut mounts", "name_hindi": "स्ट्रट माउंट जांचें", "min_value": None, "max_value": None, "unit": None},

        # ELECTRICAL
        {"category": "electrical", "name": "Test battery voltage", "name_hindi": "बैटरी वोल्टेज टेस्ट करें", "min_value": "12.4", "max_value": "12.8", "unit": "V"},
        {"category": "electrical", "name": "Check all lights working", "name_hindi": "सभी लाइट्स चेक करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "electrical", "name": "Test horn", "name_hindi": "हॉर्न टेस्ट करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "electrical", "name": "Check wiper operation", "name_hindi": "वाइपर ऑपरेशन चेक करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "electrical", "name": "Inspect fuse box", "name_hindi": "फ्यूज बॉक्स की जांच करें", "min_value": None, "max_value": None, "unit": None},

        # TYRES
        {"category": "tyres", "name": "Check tyre tread depth", "name_hindi": "टायर ट्रेड डेप्थ जांचें", "min_value": "1.6", "max_value": "8", "unit": "mm"},
        {"category": "tyres", "name": "Check tyre pressure", "name_hindi": "टायर प्रेशर जांचें", "min_value": "28", "max_value": "35", "unit": "psi"},
        {"category": "tyres", "name": "Inspect for cuts/bulges", "name_hindi": "कट/उभार के लिए जांचें", "min_value": None, "max_value": None, "unit": None},
        {"category": "tyres", "name": "Check wheel alignment", "name_hindi": "व्हील अलाइनमेंट जांचें", "min_value": None, "max_value": None, "unit": None},

        # STEERING
        {"category": "steering", "name": "Check power steering fluid", "name_hindi": "पावर स्टीयरिंग फ्लूइड जांचें", "min_value": "MIN", "max_value": "MAX", "unit": None},
        {"category": "steering", "name": "Test steering play", "name_hindi": "स्टीयरिंग प्ले टेस्ट करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "steering", "name": "Inspect tie rod ends", "name_hindi": "टाई रॉड एंड्स जांचें", "min_value": None, "max_value": None, "unit": None},

        # TRANSMISSION
        {"category": "transmission", "name": "Check clutch operation", "name_hindi": "क्लच ऑपरेशन चेक करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "transmission", "name": "Check gear shifting", "name_hindi": "गियर शिफ्टिंग चेक करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "transmission", "name": "Inspect CV boots", "name_hindi": "सीवी बूट्स की जांच करें", "min_value": None, "max_value": None, "unit": None},

        # EXHAUST
        {"category": "exhaust", "name": "Inspect exhaust system", "name_hindi": "एग्जॉस्ट सिस्टम की जांच करें", "min_value": None, "max_value": None, "unit": None},
        {"category": "exhaust", "name": "Check silencer condition", "name_hindi": "साइलेंसर की स्थिति जांचें", "min_value": None, "max_value": None, "unit": None},

        # GENERAL
        {"category": "general", "name": "Check all fluid levels", "name_hindi": "सभी फ्लूइड लेवल जांचें", "min_value": None, "max_value": None, "unit": None},
        {"category": "general", "name": "Visual inspection under vehicle", "name_hindi": "वाहन के नीचे विजुअल इंस्पेक्शन", "min_value": None, "max_value": None, "unit": None},
        {"category": "general", "name": "Test drive assessment", "name_hindi": "टेस्ट ड्राइव असेसमेंट", "min_value": None, "max_value": None, "unit": None},
    ]

    # Insert checklist items for each brand checklist
    checklists = ['maruti_swift', 'maruti_baleno', 'maruti_dzire', 'maruti_ertiga', 'maruti_generic', 'default_generic']

    for checklist_id in checklists:
        for idx, item in enumerate(common_checklist_items):
            item_id = f"{checklist_id}_{item['category']}_{idx+1}"
            op.execute(
                sa.text("""
                    INSERT INTO brand_checklist_items
                    (id, checklist_id, category, name, name_hindi, description, min_value, max_value, unit, display_order)
                    VALUES (:id, :checklist_id, :category, :name, :name_hindi, NULL, :min_value, :max_value, :unit, :display_order)
                """).bindparams(
                    id=item_id,
                    checklist_id=checklist_id,
                    category=item["category"],
                    name=item["name"],
                    name_hindi=item["name_hindi"],
                    min_value=item["min_value"],
                    max_value=item["max_value"],
                    unit=item["unit"],
                    display_order=idx + 1,
                )
            )

    # Add Swift-specific items
    swift_specific_items = [
        {"category": "engine", "name": "Check K-Series engine timing chain", "name_hindi": "K-सीरीज इंजन टाइमिंग चेन जांचें"},
        {"category": "ac_cooling", "name": "Inspect automatic climate control", "name_hindi": "ऑटोमैटिक क्लाइमेट कंट्रोल जांचें"},
    ]
    for idx, item in enumerate(swift_specific_items):
        item_id = f"maruti_swift_specific_{idx+1}"
        op.execute(
            sa.text("""
                INSERT INTO brand_checklist_items
                (id, checklist_id, category, name, name_hindi, display_order)
                VALUES (:id, 'maruti_swift', :category, :name, :name_hindi, :display_order)
            """).bindparams(
                id=item_id,
                category=item["category"],
                name=item["name"],
                name_hindi=item["name_hindi"],
                display_order=100 + idx,
            )
        )

    # Add Ertiga-specific items (MPV-specific)
    ertiga_specific_items = [
        {"category": "ac_cooling", "name": "Check rear AC vents", "name_hindi": "रियर एसी वेंट्स जांचें"},
        {"category": "suspension", "name": "Inspect rear coil springs (MPV load)", "name_hindi": "रियर कॉइल स्प्रिंग्स जांचें (MPV लोड)"},
        {"category": "general", "name": "Check sliding door operation", "name_hindi": "स्लाइडिंग डोर ऑपरेशन चेक करें"},
    ]
    for idx, item in enumerate(ertiga_specific_items):
        item_id = f"maruti_ertiga_specific_{idx+1}"
        op.execute(
            sa.text("""
                INSERT INTO brand_checklist_items
                (id, checklist_id, category, name, name_hindi, display_order)
                VALUES (:id, 'maruti_ertiga', :category, :name, :name_hindi, :display_order)
            """).bindparams(
                id=item_id,
                category=item["category"],
                name=item["name"],
                name_hindi=item["name_hindi"],
                display_order=100 + idx,
            )
        )


def downgrade() -> None:
    # Delete all seeded data
    op.execute(sa.text("DELETE FROM brand_checklist_items"))
    op.execute(sa.text("DELETE FROM brand_checklists"))
    op.execute(sa.text("DELETE FROM service_type_rules WHERE tenant_id IS NULL"))
    op.execute(sa.text("DELETE FROM repair_options WHERE tenant_id IS NULL"))
    op.execute(sa.text("DELETE FROM maintenance_options WHERE tenant_id IS NULL"))
