"""
Seed data for Vehicle Service Job Card System.

Contains predefined categories and standard issues for Indian automotive service centers.
Supports Hinglish (Hindi-English mix) keywords for better AI matching.
"""

from typing import List, Dict, Any


# ============== ISSUE CATEGORIES ==============
# 10 standard categories covering all vehicle service areas

ISSUE_CATEGORIES: List[Dict[str, Any]] = [
    {
        "code": "ENG",
        "name": "Engine",
        "name_hi": "इंजन",
        "description": "Engine related issues including performance, noise, starting problems",
        "display_order": 1,
        "icon": "engine",
    },
    {
        "code": "BRK",
        "name": "Brakes",
        "name_hi": "ब्रेक",
        "description": "Brake system issues including pads, discs, ABS, handbrake",
        "display_order": 2,
        "icon": "brake",
    },
    {
        "code": "TRN",
        "name": "Transmission",
        "name_hi": "गियरबॉक्स",
        "description": "Gearbox, clutch, and transmission related issues",
        "display_order": 3,
        "icon": "transmission",
    },
    {
        "code": "SUS",
        "name": "Suspension & Steering",
        "name_hi": "सस्पेंशन और स्टीयरिंग",
        "description": "Shock absorbers, struts, steering rack, power steering",
        "display_order": 4,
        "icon": "suspension",
    },
    {
        "code": "ELE",
        "name": "Electrical",
        "name_hi": "इलेक्ट्रिकल",
        "description": "Battery, alternator, starter, wiring, sensors",
        "display_order": 5,
        "icon": "electrical",
    },
    {
        "code": "ACC",
        "name": "AC & Cooling",
        "name_hi": "एसी और कूलिंग",
        "description": "Air conditioning, radiator, cooling system, heater",
        "display_order": 6,
        "icon": "ac",
    },
    {
        "code": "BDY",
        "name": "Body & Exterior",
        "name_hi": "बॉडी",
        "description": "Dents, scratches, paint, panels, mirrors, windshield",
        "display_order": 7,
        "icon": "body",
    },
    {
        "code": "TYR",
        "name": "Tyres & Wheels",
        "name_hi": "टायर और व्हील",
        "description": "Tyres, wheel alignment, balancing, alloys",
        "display_order": 8,
        "icon": "tyre",
    },
    {
        "code": "SRV",
        "name": "General Service",
        "name_hi": "जनरल सर्विस",
        "description": "Oil change, filters, fluid top-up, general maintenance",
        "display_order": 9,
        "icon": "service",
    },
    {
        "code": "OTH",
        "name": "Other",
        "name_hi": "अन्य",
        "description": "Miscellaneous issues not covered by other categories",
        "display_order": 10,
        "icon": "other",
    },
]


# ============== STANDARD ISSUES ==============
# 40+ standard issues across all categories with Hinglish keywords

STANDARD_ISSUES: List[Dict[str, Any]] = [
    # ===== ENGINE (ENG) =====
    {
        "code": "ENG-001",
        "category_code": "ENG",
        "name": "Engine overheating",
        "description": "Engine temperature rising above normal, warning light on",
        "keywords": ["overheat", "garam", "temperature", "गरम", "heating", "taapman"],
        "avg_labor_hours": 2.0,
    },
    {
        "code": "ENG-002",
        "category_code": "ENG",
        "name": "Engine misfiring",
        "description": "Engine running rough, vibration, power loss",
        "keywords": ["misfire", "rough", "vibration", "hilna", "kandpan", "झटका"],
        "avg_labor_hours": 1.5,
    },
    {
        "code": "ENG-003",
        "category_code": "ENG",
        "name": "Engine oil leak",
        "description": "Oil leaking from engine, visible oil spots",
        "keywords": ["oil leak", "tel", "leak", "तेल", "rishna", "रिसाव"],
        "avg_labor_hours": 2.5,
    },
    {
        "code": "ENG-004",
        "category_code": "ENG",
        "name": "Starting problem",
        "description": "Engine cranks but doesn't start, hard starting",
        "keywords": ["start", "chalu", "shuru", "स्टार्ट", "crank", "ghurghur"],
        "avg_labor_hours": 1.5,
    },
    {
        "code": "ENG-005",
        "category_code": "ENG",
        "name": "Engine noise - knocking",
        "description": "Unusual knocking or tapping sound from engine",
        "keywords": ["knock", "awaaz", "आवाज़", "thak thak", "noise", "khat khat"],
        "avg_labor_hours": 3.0,
    },
    {
        "code": "ENG-006",
        "category_code": "ENG",
        "name": "Loss of power",
        "description": "Reduced engine power, poor acceleration",
        "keywords": ["power loss", "pickup", "पिकअप नहीं", "dum", "acceleration"],
        "avg_labor_hours": 2.0,
    },
    {
        "code": "ENG-007",
        "category_code": "ENG",
        "name": "Check engine light on",
        "description": "Engine warning light illuminated on dashboard",
        "keywords": ["check engine", "warning", "light", "indicator", "malfunction"],
        "avg_labor_hours": 1.0,
    },
    {
        "code": "ENG-008",
        "category_code": "ENG",
        "name": "Excessive smoke - white",
        "description": "White smoke from exhaust, possible coolant leak",
        "keywords": ["white smoke", "safed dhuan", "सफेद धुआं", "exhaust"],
        "avg_labor_hours": 3.0,
    },
    {
        "code": "ENG-009",
        "category_code": "ENG",
        "name": "Excessive smoke - black",
        "description": "Black smoke from exhaust, rich fuel mixture",
        "keywords": ["black smoke", "kala dhuan", "काला धुआं", "fuel"],
        "avg_labor_hours": 2.0,
    },

    # ===== BRAKES (BRK) =====
    {
        "code": "BRK-001",
        "category_code": "BRK",
        "name": "Brake noise - squealing",
        "description": "High pitched squealing noise when braking",
        "keywords": ["squeal", "brake noise", "cheenchich", "चीं चीं", "awaaz"],
        "avg_labor_hours": 1.5,
    },
    {
        "code": "BRK-002",
        "category_code": "BRK",
        "name": "Brake pads worn",
        "description": "Brake pads worn below safe thickness",
        "keywords": ["brake pad", "pad", "ghisa", "worn", "घिसा"],
        "avg_labor_hours": 1.0,
    },
    {
        "code": "BRK-003",
        "category_code": "BRK",
        "name": "Brake disc worn/warped",
        "description": "Brake disc worn or warped causing vibration",
        "keywords": ["disc", "rotor", "vibration", "warped", "tedha"],
        "avg_labor_hours": 2.0,
    },
    {
        "code": "BRK-004",
        "category_code": "BRK",
        "name": "Soft brake pedal",
        "description": "Brake pedal feels soft or spongy",
        "keywords": ["soft brake", "naram", "spongy", "pedal", "मुलायम"],
        "avg_labor_hours": 1.5,
    },
    {
        "code": "BRK-005",
        "category_code": "BRK",
        "name": "Brake fluid leak",
        "description": "Brake fluid leaking from lines or calipers",
        "keywords": ["brake fluid", "leak", "brake oil", "fluid"],
        "avg_labor_hours": 2.0,
    },
    {
        "code": "BRK-006",
        "category_code": "BRK",
        "name": "ABS warning light",
        "description": "ABS warning light on dashboard",
        "keywords": ["ABS", "anti-lock", "warning", "light"],
        "avg_labor_hours": 1.5,
    },
    {
        "code": "BRK-007",
        "category_code": "BRK",
        "name": "Handbrake not holding",
        "description": "Parking brake not holding vehicle properly",
        "keywords": ["handbrake", "parking", "haath brake", "हैंडब्रेक"],
        "avg_labor_hours": 1.0,
    },

    # ===== TRANSMISSION (TRN) =====
    {
        "code": "TRN-001",
        "category_code": "TRN",
        "name": "Gear shifting hard",
        "description": "Difficulty shifting gears, stiff gear lever",
        "keywords": ["gear", "shift", "gadi", "hard", "mushkil"],
        "avg_labor_hours": 2.5,
    },
    {
        "code": "TRN-002",
        "category_code": "TRN",
        "name": "Clutch slipping",
        "description": "Clutch not engaging properly, slipping under load",
        "keywords": ["clutch", "slip", "फिसलना", "engage"],
        "avg_labor_hours": 4.0,
    },
    {
        "code": "TRN-003",
        "category_code": "TRN",
        "name": "Clutch noise",
        "description": "Noise when pressing or releasing clutch",
        "keywords": ["clutch noise", "awaaz", "bearing", "release"],
        "avg_labor_hours": 3.0,
    },
    {
        "code": "TRN-004",
        "category_code": "TRN",
        "name": "Gear popping out",
        "description": "Gear slipping out of position",
        "keywords": ["gear pop", "nikal", "slip out", "gear out"],
        "avg_labor_hours": 3.5,
    },
    {
        "code": "TRN-005",
        "category_code": "TRN",
        "name": "Transmission fluid leak",
        "description": "Gearbox oil leaking",
        "keywords": ["transmission", "gearbox", "oil", "leak"],
        "avg_labor_hours": 2.0,
    },

    # ===== SUSPENSION & STEERING (SUS) =====
    {
        "code": "SUS-001",
        "category_code": "SUS",
        "name": "Suspension noise",
        "description": "Clunking or rattling from suspension",
        "keywords": ["suspension", "noise", "khatkhat", "rattle", "clunk"],
        "avg_labor_hours": 2.0,
    },
    {
        "code": "SUS-002",
        "category_code": "SUS",
        "name": "Shock absorber worn",
        "description": "Shock absorbers worn, bouncy ride",
        "keywords": ["shock", "shocker", "bounce", "झूला", "absorber"],
        "avg_labor_hours": 2.5,
    },
    {
        "code": "SUS-003",
        "category_code": "SUS",
        "name": "Steering heavy",
        "description": "Steering wheel hard to turn",
        "keywords": ["steering", "heavy", "bhari", "भारी", "hard turn"],
        "avg_labor_hours": 1.5,
    },
    {
        "code": "SUS-004",
        "category_code": "SUS",
        "name": "Steering vibration",
        "description": "Vibration in steering wheel",
        "keywords": ["steering vibration", "hilna", "shake", "कांपना"],
        "avg_labor_hours": 1.5,
    },
    {
        "code": "SUS-005",
        "category_code": "SUS",
        "name": "Vehicle pulling to side",
        "description": "Vehicle pulls to one side while driving",
        "keywords": ["pull", "side", "alignment", "katna", "कटना"],
        "avg_labor_hours": 1.0,
    },
    {
        "code": "SUS-006",
        "category_code": "SUS",
        "name": "Power steering leak",
        "description": "Power steering fluid leaking",
        "keywords": ["power steering", "leak", "fluid"],
        "avg_labor_hours": 1.5,
    },

    # ===== ELECTRICAL (ELE) =====
    {
        "code": "ELE-001",
        "category_code": "ELE",
        "name": "Battery dead/weak",
        "description": "Battery not holding charge, weak cranking",
        "keywords": ["battery", "dead", "weak", "बैटरी", "charge"],
        "avg_labor_hours": 0.5,
    },
    {
        "code": "ELE-002",
        "category_code": "ELE",
        "name": "Alternator problem",
        "description": "Alternator not charging battery properly",
        "keywords": ["alternator", "charge", "dynamo"],
        "avg_labor_hours": 1.5,
    },
    {
        "code": "ELE-003",
        "category_code": "ELE",
        "name": "Lights not working",
        "description": "Headlights, taillights, or indicators not working",
        "keywords": ["light", "headlight", "indicator", "batti", "बत्ती"],
        "avg_labor_hours": 1.0,
    },
    {
        "code": "ELE-004",
        "category_code": "ELE",
        "name": "Power window issue",
        "description": "Power windows not working or slow",
        "keywords": ["window", "power window", "khidki", "खिड़की"],
        "avg_labor_hours": 1.0,
    },
    {
        "code": "ELE-005",
        "category_code": "ELE",
        "name": "Central locking problem",
        "description": "Central locking not working properly",
        "keywords": ["lock", "central", "key", "remote", "taala"],
        "avg_labor_hours": 1.0,
    },
    {
        "code": "ELE-006",
        "category_code": "ELE",
        "name": "Music system issue",
        "description": "Music system, speakers, or Bluetooth not working",
        "keywords": ["music", "speaker", "bluetooth", "stereo", "audio"],
        "avg_labor_hours": 1.0,
    },

    # ===== AC & COOLING (ACC) =====
    {
        "code": "ACC-001",
        "category_code": "ACC",
        "name": "AC not cooling",
        "description": "Air conditioning not providing cold air",
        "keywords": ["AC", "cooling", "thanda", "ठंडा नहीं", "cold"],
        "avg_labor_hours": 1.5,
    },
    {
        "code": "ACC-002",
        "category_code": "ACC",
        "name": "AC gas leak",
        "description": "Refrigerant leak in AC system",
        "keywords": ["AC gas", "refrigerant", "leak", "gas kam"],
        "avg_labor_hours": 2.0,
    },
    {
        "code": "ACC-003",
        "category_code": "ACC",
        "name": "AC compressor noise",
        "description": "Unusual noise from AC compressor",
        "keywords": ["compressor", "AC noise", "awaaz"],
        "avg_labor_hours": 2.5,
    },
    {
        "code": "ACC-004",
        "category_code": "ACC",
        "name": "Radiator leak",
        "description": "Coolant leaking from radiator",
        "keywords": ["radiator", "coolant", "leak", "pani"],
        "avg_labor_hours": 2.0,
    },
    {
        "code": "ACC-005",
        "category_code": "ACC",
        "name": "Heater not working",
        "description": "Cabin heater not providing warm air",
        "keywords": ["heater", "warm", "garam hawa", "blower"],
        "avg_labor_hours": 1.5,
    },

    # ===== BODY & EXTERIOR (BDY) =====
    {
        "code": "BDY-001",
        "category_code": "BDY",
        "name": "Dent repair",
        "description": "Body panel dent requiring repair",
        "keywords": ["dent", "pichka", "पिचका", "daba"],
        "avg_labor_hours": 2.0,
    },
    {
        "code": "BDY-002",
        "category_code": "BDY",
        "name": "Scratch repair",
        "description": "Paint scratch requiring repair",
        "keywords": ["scratch", "kharoch", "खरोंच", "paint"],
        "avg_labor_hours": 1.5,
    },
    {
        "code": "BDY-003",
        "category_code": "BDY",
        "name": "Windshield crack",
        "description": "Windshield cracked or chipped",
        "keywords": ["windshield", "glass", "crack", "chip", "kaanch"],
        "avg_labor_hours": 1.0,
    },
    {
        "code": "BDY-004",
        "category_code": "BDY",
        "name": "Mirror damaged",
        "description": "Side mirror broken or damaged",
        "keywords": ["mirror", "ORVM", "side mirror", "shesha"],
        "avg_labor_hours": 0.5,
    },
    {
        "code": "BDY-005",
        "category_code": "BDY",
        "name": "Door handle issue",
        "description": "Door handle broken or not working",
        "keywords": ["door", "handle", "darwaza", "दरवाज़ा"],
        "avg_labor_hours": 1.0,
    },

    # ===== TYRES & WHEELS (TYR) =====
    {
        "code": "TYR-001",
        "category_code": "TYR",
        "name": "Tyre puncture",
        "description": "Tyre has puncture, air leaking",
        "keywords": ["puncture", "panchar", "पंचर", "flat"],
        "avg_labor_hours": 0.5,
    },
    {
        "code": "TYR-002",
        "category_code": "TYR",
        "name": "Tyre worn",
        "description": "Tyre tread worn, needs replacement",
        "keywords": ["tyre worn", "ghisa", "tread", "टायर घिसा"],
        "avg_labor_hours": 0.5,
    },
    {
        "code": "TYR-003",
        "category_code": "TYR",
        "name": "Wheel alignment needed",
        "description": "Vehicle needs wheel alignment",
        "keywords": ["alignment", "seedha", "सीधा नहीं", "pulling"],
        "avg_labor_hours": 1.0,
    },
    {
        "code": "TYR-004",
        "category_code": "TYR",
        "name": "Wheel balancing needed",
        "description": "Wheels need balancing",
        "keywords": ["balance", "vibration", "wheel balance"],
        "avg_labor_hours": 0.5,
    },
    {
        "code": "TYR-005",
        "category_code": "TYR",
        "name": "Alloy wheel damaged",
        "description": "Alloy wheel bent or cracked",
        "keywords": ["alloy", "wheel", "rim", "bent"],
        "avg_labor_hours": 1.0,
    },

    # ===== GENERAL SERVICE (SRV) =====
    {
        "code": "SRV-001",
        "category_code": "SRV",
        "name": "Engine oil change",
        "description": "Regular engine oil replacement",
        "keywords": ["oil change", "tel", "service", "तेल बदलो"],
        "avg_labor_hours": 0.5,
    },
    {
        "code": "SRV-002",
        "category_code": "SRV",
        "name": "Air filter replacement",
        "description": "Air filter needs replacement",
        "keywords": ["air filter", "filter", "hawa filter"],
        "avg_labor_hours": 0.25,
    },
    {
        "code": "SRV-003",
        "category_code": "SRV",
        "name": "Oil filter replacement",
        "description": "Oil filter needs replacement",
        "keywords": ["oil filter", "tel filter"],
        "avg_labor_hours": 0.25,
    },
    {
        "code": "SRV-004",
        "category_code": "SRV",
        "name": "Fuel filter replacement",
        "description": "Fuel filter needs replacement",
        "keywords": ["fuel filter", "petrol filter", "diesel filter"],
        "avg_labor_hours": 0.5,
    },
    {
        "code": "SRV-005",
        "category_code": "SRV",
        "name": "Spark plug replacement",
        "description": "Spark plugs need replacement",
        "keywords": ["spark plug", "plug", "ignition"],
        "avg_labor_hours": 1.0,
    },
    {
        "code": "SRV-006",
        "category_code": "SRV",
        "name": "Coolant top-up/flush",
        "description": "Coolant needs topping up or flushing",
        "keywords": ["coolant", "antifreeze", "pani"],
        "avg_labor_hours": 0.5,
    },
    {
        "code": "SRV-007",
        "category_code": "SRV",
        "name": "Wiper blade replacement",
        "description": "Wiper blades worn, need replacement",
        "keywords": ["wiper", "blade", "poncha"],
        "avg_labor_hours": 0.25,
    },
]


# ============== INSPECTION CHECKLIST ITEMS ==============
# Standard vehicle inspection checklist for service centers

INSPECTION_CHECKLIST = {
    "exterior": [
        {"item": "Body dents/scratches", "description": "Check all panels for dents and scratches"},
        {"item": "Windshield condition", "description": "Check for cracks, chips, or damage"},
        {"item": "Wiper blades", "description": "Check wiper blade condition and operation"},
        {"item": "All lights working", "description": "Test headlights, taillights, indicators, fog lights"},
        {"item": "Side mirrors", "description": "Check ORVM condition and adjustment"},
        {"item": "Door handles/locks", "description": "Test all door handles and locks"},
        {"item": "Fuel cap", "description": "Check fuel cap seal and condition"},
        {"item": "Number plate condition", "description": "Check visibility and legality"},
    ],
    "interior": [
        {"item": "Seat condition", "description": "Check seat fabric/leather, adjustments"},
        {"item": "Seat belts", "description": "Check seat belt operation and condition"},
        {"item": "Dashboard warning lights", "description": "Check for active warning lights"},
        {"item": "Horn", "description": "Test horn operation"},
        {"item": "AC vents", "description": "Check AC vent operation and direction"},
        {"item": "Power windows", "description": "Test all power window operation"},
        {"item": "Central locking", "description": "Test central locking from all doors"},
        {"item": "Music system", "description": "Test audio system and speakers"},
        {"item": "Interior lights", "description": "Test cabin lights, reading lights"},
        {"item": "Pedal condition", "description": "Check accelerator, brake, clutch pedals"},
    ],
    "under_hood": [
        {"item": "Engine oil level", "description": "Check oil level and condition"},
        {"item": "Coolant level", "description": "Check coolant level in reservoir"},
        {"item": "Brake fluid level", "description": "Check brake fluid level and color"},
        {"item": "Power steering fluid", "description": "Check power steering fluid level"},
        {"item": "Washer fluid", "description": "Check windshield washer fluid level"},
        {"item": "Battery condition", "description": "Check battery terminals, corrosion, voltage"},
        {"item": "Air filter", "description": "Check air filter condition"},
        {"item": "Drive belts", "description": "Check belt tension and wear"},
        {"item": "Hoses condition", "description": "Check all hoses for cracks/leaks"},
        {"item": "Visible leaks", "description": "Check for any fluid leaks"},
    ],
    "under_body": [
        {"item": "Oil leaks", "description": "Check for engine/transmission oil leaks"},
        {"item": "Exhaust system", "description": "Check exhaust pipes, muffler condition"},
        {"item": "Suspension components", "description": "Visual check of suspension parts"},
        {"item": "CV joints/boots", "description": "Check CV joint boots for damage"},
        {"item": "Fuel lines", "description": "Check fuel line condition"},
        {"item": "Brake lines", "description": "Check brake line condition"},
        {"item": "Frame/chassis", "description": "Check for rust or damage"},
    ],
    "electrical": [
        {"item": "Battery terminals", "description": "Check for corrosion and tight connection"},
        {"item": "Alternator charging", "description": "Test charging voltage"},
        {"item": "Starter motor", "description": "Check starter operation"},
        {"item": "Fuse box", "description": "Visual inspection of fuses"},
        {"item": "Earth connections", "description": "Check ground wire connections"},
    ],
    "safety": [
        {"item": "Brake pad thickness", "description": "Measure brake pad wear"},
        {"item": "Brake disc condition", "description": "Check disc thickness and surface"},
        {"item": "Tyre tread depth", "description": "Measure tread depth all tyres"},
        {"item": "Tyre pressure", "description": "Check and adjust tyre pressure"},
        {"item": "Wheel condition", "description": "Check wheels for damage"},
        {"item": "Steering play", "description": "Check for excessive steering play"},
        {"item": "Airbag warning", "description": "Check airbag warning light status"},
        {"item": "Spare tyre", "description": "Check spare tyre condition and pressure"},
        {"item": "Jack and tools", "description": "Verify jack and tool kit present"},
    ],
}


# ============== COMMON PARTS CATALOG ==============
# Frequently used parts for quick reference with typical prices (INR)

COMMON_PARTS_CATALOG = [
    # Engine
    {"code": "ENG-OIL-5W30", "name": "Engine Oil 5W-30 (4L)", "category": "Engine", "unit_price": 2500},
    {"code": "ENG-OIL-5W40", "name": "Engine Oil 5W-40 (4L)", "category": "Engine", "unit_price": 3000},
    {"code": "ENG-FILTER-OIL", "name": "Oil Filter", "category": "Engine", "unit_price": 350},
    {"code": "ENG-FILTER-AIR", "name": "Air Filter", "category": "Engine", "unit_price": 500},
    {"code": "ENG-FILTER-FUEL", "name": "Fuel Filter", "category": "Engine", "unit_price": 600},
    {"code": "ENG-SPARKPLUG", "name": "Spark Plug (per piece)", "category": "Engine", "unit_price": 400},
    {"code": "ENG-COIL", "name": "Ignition Coil", "category": "Engine", "unit_price": 2500},
    {"code": "ENG-BELT-TIMING", "name": "Timing Belt Kit", "category": "Engine", "unit_price": 4500},
    {"code": "ENG-BELT-FAN", "name": "Fan Belt", "category": "Engine", "unit_price": 800},

    # Brakes
    {"code": "BRK-PAD-FRONT", "name": "Front Brake Pads (Set)", "category": "Brakes", "unit_price": 2000},
    {"code": "BRK-PAD-REAR", "name": "Rear Brake Pads (Set)", "category": "Brakes", "unit_price": 1800},
    {"code": "BRK-DISC-FRONT", "name": "Front Brake Disc (Each)", "category": "Brakes", "unit_price": 3500},
    {"code": "BRK-DISC-REAR", "name": "Rear Brake Disc (Each)", "category": "Brakes", "unit_price": 3000},
    {"code": "BRK-FLUID", "name": "Brake Fluid DOT 4 (500ml)", "category": "Brakes", "unit_price": 350},
    {"code": "BRK-CALIPER", "name": "Brake Caliper", "category": "Brakes", "unit_price": 5000},

    # Transmission
    {"code": "TRN-OIL-GEAR", "name": "Gear Oil (1L)", "category": "Transmission", "unit_price": 600},
    {"code": "TRN-CLUTCH-KIT", "name": "Clutch Kit Complete", "category": "Transmission", "unit_price": 8000},
    {"code": "TRN-BEARING", "name": "Release Bearing", "category": "Transmission", "unit_price": 1500},

    # Suspension
    {"code": "SUS-SHOCKER-FRONT", "name": "Front Shock Absorber", "category": "Suspension", "unit_price": 3500},
    {"code": "SUS-SHOCKER-REAR", "name": "Rear Shock Absorber", "category": "Suspension", "unit_price": 2500},
    {"code": "SUS-LINK-ROD", "name": "Stabilizer Link", "category": "Suspension", "unit_price": 1200},
    {"code": "SUS-BUSH", "name": "Suspension Bush Set", "category": "Suspension", "unit_price": 800},

    # Electrical
    {"code": "ELE-BATTERY-45AH", "name": "Battery 45AH", "category": "Electrical", "unit_price": 5500},
    {"code": "ELE-BATTERY-60AH", "name": "Battery 60AH", "category": "Electrical", "unit_price": 7000},
    {"code": "ELE-ALTERNATOR", "name": "Alternator", "category": "Electrical", "unit_price": 8000},
    {"code": "ELE-STARTER", "name": "Starter Motor", "category": "Electrical", "unit_price": 6000},
    {"code": "ELE-BULB-HEAD", "name": "Headlight Bulb H4", "category": "Electrical", "unit_price": 350},

    # AC
    {"code": "ACC-GAS-R134A", "name": "AC Gas R134A (per can)", "category": "AC", "unit_price": 800},
    {"code": "ACC-COMPRESSOR", "name": "AC Compressor", "category": "AC", "unit_price": 15000},
    {"code": "ACC-CONDENSER", "name": "AC Condenser", "category": "AC", "unit_price": 6000},
    {"code": "ACC-FILTER-CABIN", "name": "Cabin Air Filter", "category": "AC", "unit_price": 600},

    # Cooling
    {"code": "COOL-COOLANT", "name": "Coolant (2L)", "category": "Cooling", "unit_price": 500},
    {"code": "COOL-THERMOSTAT", "name": "Thermostat", "category": "Cooling", "unit_price": 1200},
    {"code": "COOL-WATERPUMP", "name": "Water Pump", "category": "Cooling", "unit_price": 3500},
    {"code": "COOL-RADIATOR", "name": "Radiator", "category": "Cooling", "unit_price": 8000},

    # Tyres (common sizes)
    {"code": "TYR-155-80R13", "name": "Tyre 155/80 R13", "category": "Tyres", "unit_price": 3500},
    {"code": "TYR-165-80R14", "name": "Tyre 165/80 R14", "category": "Tyres", "unit_price": 4000},
    {"code": "TYR-185-65R15", "name": "Tyre 185/65 R15", "category": "Tyres", "unit_price": 5000},
    {"code": "TYR-205-55R16", "name": "Tyre 205/55 R16", "category": "Tyres", "unit_price": 6500},

    # Wipers
    {"code": "WIP-BLADE-20", "name": "Wiper Blade 20 inch", "category": "Wipers", "unit_price": 400},
    {"code": "WIP-BLADE-22", "name": "Wiper Blade 22 inch", "category": "Wipers", "unit_price": 450},
    {"code": "WIP-FLUID", "name": "Washer Fluid (1L)", "category": "Wipers", "unit_price": 150},
]


# ============== LABOR RATE DEFAULTS ==============
# Default labor rates by skill level (INR per hour)

DEFAULT_LABOR_RATES = {
    "basic": 400,      # Oil change, filters, minor work
    "standard": 500,   # General repairs, brake work
    "skilled": 600,    # Engine work, transmission
    "specialist": 800, # AC, electrical diagnostics
    "expert": 1000,    # Engine overhaul, complex repairs
}
