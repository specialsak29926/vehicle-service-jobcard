"""
Regex patterns and checklist configuration for dealership template.

Supports Hinglish (Hindi-English mix) patterns for Indian automotive context.
Each subcategory has multiple checklist items with regex patterns and keywords.
"""

from app.models.dealership_template import SubcategoryCode, ServiceType


# =============================================================================
# Subcategory Configuration
# =============================================================================

SUBCATEGORY_CONFIG = {
    SubcategoryCode.TUNE_UP: {
        "name": "Tune-Up",
        "name_hi": "ट्यून-अप",
        "description": "Engine tuning and general service",
        "default_service_type": ServiceType.MAINTENANCE,
        "display_order": 1,
        "items": [
            {
                "code": "TU-001",
                "name": "Engine Tune-Up / General Service",
                "name_hi": "इंजन ट्यून-अप / जनरल सर्विस",
                "patterns": [
                    r"(?i)tune[\s-]?up",
                    r"(?i)engine\s+tune",
                    r"(?i)general\s+service",
                    r"(?i)ट्यून[\s-]?अप",
                    r"(?i)टुनिंग",
                    r"(?i)जनरल\s*सर्विस",
                ],
                "keywords": ["tune", "tuning", "general service", "ट्यून", "सर्विस"],
            },
            {
                "code": "TU-002",
                "name": "Spark Plug Check/Replace",
                "name_hi": "स्पार्क प्लग चेक/बदलना",
                "patterns": [
                    r"(?i)spark\s*plug",
                    r"(?i)स्पार्क\s*प्लग",
                    r"(?i)plug\s*(change|replace|check|बदल|चेक)",
                    r"(?i)ignition\s*plug",
                ],
                "keywords": ["spark", "plug", "ignition", "स्पार्क", "प्लग"],
            },
            {
                "code": "TU-003",
                "name": "Air Filter Check/Replace",
                "name_hi": "एयर फ़िल्टर चेक/बदलना",
                "patterns": [
                    r"(?i)air\s*filter",
                    r"(?i)एयर\s*फ़िल्टर",
                    r"(?i)filter\s*(clean|dirty|change|साफ|गंदा|बदल)",
                ],
                "keywords": ["air filter", "filter", "एयर", "फ़िल्टर"],
            },
            {
                "code": "TU-004",
                "name": "Oil Change",
                "name_hi": "तेल बदलना",
                "patterns": [
                    r"(?i)oil\s*(change|service|replacement)",
                    r"(?i)तेल\s*(बदल|सर्विस)",
                    r"(?i)engine\s*oil",
                    r"(?i)इंजन\s*ऑयल",
                    r"(?i)mobil|castrol|shell",
                ],
                "keywords": ["oil", "तेल", "ऑयल", "lubricant"],
            },
            {
                "code": "TU-005",
                "name": "Fuel Filter Check/Replace",
                "name_hi": "फ्यूल फ़िल्टर चेक/बदलना",
                "patterns": [
                    r"(?i)fuel\s*filter",
                    r"(?i)फ्यूल\s*फ़िल्टर",
                    r"(?i)petrol\s*filter",
                    r"(?i)diesel\s*filter",
                ],
                "keywords": ["fuel filter", "petrol filter", "फ्यूल", "पेट्रोल"],
            },
        ],
    },

    SubcategoryCode.WHEEL_ALIGNMENT: {
        "name": "Wheel Alignment",
        "name_hi": "व्हील अलाइनमेंट",
        "description": "Wheel alignment and balancing",
        "default_service_type": ServiceType.MAINTENANCE,
        "display_order": 2,
        "items": [
            {
                "code": "WA-001",
                "name": "Wheel Alignment Check/Adjust",
                "name_hi": "व्हील अलाइनमेंट चेक/एडजस्ट",
                "patterns": [
                    r"(?i)wheel\s*alignment",
                    r"(?i)alignment\s*(check|adjust|setting|करो)",
                    r"(?i)व्हील\s*अलाइनमेंट",
                    r"(?i)gadi\s*(sidhi|seedhi|सीधी)\s*nahi",
                    r"(?i)car\s*pull(ing)?\s*(left|right|side)",
                    r"(?i)steering\s*(off|drift|pull)",
                ],
                "keywords": ["alignment", "sidha", "pulling", "अलाइनमेंट", "सीधी"],
            },
            {
                "code": "WA-002",
                "name": "Wheel Balancing",
                "name_hi": "व्हील बैलेंसिंग",
                "patterns": [
                    r"(?i)wheel\s*balanc",
                    r"(?i)tire\s*balanc",
                    r"(?i)tyre\s*balanc",
                    r"(?i)व्हील\s*बैलेंस",
                    r"(?i)vibrat.*wheel",
                    r"(?i)wheel.*vibrat",
                    r"(?i)shimmy",
                ],
                "keywords": ["balance", "vibration", "बैलेंस", "shimmy"],
            },
            {
                "code": "WA-003",
                "name": "Tyre Rotation",
                "name_hi": "टायर रोटेशन",
                "patterns": [
                    r"(?i)t[iy]re\s*rotat",
                    r"(?i)wheel\s*rotat",
                    r"(?i)टायर\s*रोटेशन",
                ],
                "keywords": ["tyre rotation", "tire rotation", "rotate wheels"],
            },
        ],
    },

    SubcategoryCode.BRAKES: {
        "name": "Brakes",
        "name_hi": "ब्रेक",
        "description": "Brake system inspection and repair",
        "default_service_type": ServiceType.REPAIR,
        "display_order": 3,
        "items": [
            {
                "code": "BRK-001",
                "name": "Brake Pad Check/Replace",
                "name_hi": "ब्रेक पैड चेक/बदलना",
                "patterns": [
                    r"(?i)brake\s*pad",
                    r"(?i)pad\s*(worn|ghisa|घिसा|replace|change|low|कम)",
                    r"(?i)ब्रेक\s*पैड",
                    r"(?i)brake\s*(ghisa|घिसा|worn)",
                    r"(?i)front\s*pad|rear\s*pad",
                ],
                "keywords": ["brake pad", "pad", "ब्रेक पैड", "पैड"],
            },
            {
                "code": "BRK-002",
                "name": "Brake Disc/Rotor Check/Replace",
                "name_hi": "ब्रेक डिस्क चेक/बदलना",
                "patterns": [
                    r"(?i)brake\s*disc",
                    r"(?i)brake\s*rotor",
                    r"(?i)disc\s*(worn|warped|घिसा|टेढ़ा)",
                    r"(?i)ब्रेक\s*डिस्क",
                    r"(?i)rotor\s*(worn|warp)",
                ],
                "keywords": ["disc", "rotor", "डिस्क", "रोटर"],
            },
            {
                "code": "BRK-003",
                "name": "Brake Noise/Squeal",
                "name_hi": "ब्रेक से आवाज़",
                "patterns": [
                    r"(?i)brake\s*(noise|sound|awaaz|आवाज़|squeal|screech)",
                    r"(?i)(noise|sound|awaaz|आवाज़).*brake",
                    r"(?i)squeal.*brake|brake.*squeal",
                    r"(?i)ब्रेक.*आवाज़",
                    r"(?i)cheenchich|चींचीं",
                ],
                "keywords": ["brake noise", "squeal", "awaaz", "आवाज़", "चीं"],
            },
            {
                "code": "BRK-004",
                "name": "Brake Fluid Check/Top-up",
                "name_hi": "ब्रेक फ्लूइड चेक/टॉप-अप",
                "patterns": [
                    r"(?i)brake\s*fluid",
                    r"(?i)brake\s*oil",
                    r"(?i)ब्रेक\s*(फ्लूइड|ऑयल|तेल)",
                    r"(?i)dot\s*(3|4)\s*fluid",
                ],
                "keywords": ["brake fluid", "brake oil", "ब्रेक फ्लूइड"],
            },
            {
                "code": "BRK-005",
                "name": "Handbrake/Parking Brake",
                "name_hi": "हैंडब्रेक/पार्किंग ब्रेक",
                "patterns": [
                    r"(?i)hand\s*brake",
                    r"(?i)parking\s*brake",
                    r"(?i)हैंड\s*ब्रेक",
                    r"(?i)hand\s*brake\s*(loose|tight|not\s*holding)",
                ],
                "keywords": ["handbrake", "parking brake", "हैंडब्रेक"],
            },
        ],
    },

    SubcategoryCode.SUSPENSION: {
        "name": "Suspension",
        "name_hi": "सस्पेंशन",
        "description": "Suspension and steering components",
        "default_service_type": ServiceType.REPAIR,
        "display_order": 4,
        "items": [
            {
                "code": "SUS-001",
                "name": "Shock Absorber Check/Replace",
                "name_hi": "शॉकर चेक/बदलना",
                "patterns": [
                    r"(?i)shock\s*absorber",
                    r"(?i)shocker",
                    r"(?i)शॉकर",
                    r"(?i)shock\s*(leak|leaking|worn|कमज़ोर)",
                    r"(?i)bounce|bouncy|झूला",
                    r"(?i)ride\s*(harsh|rough|hard)",
                ],
                "keywords": ["shock", "shocker", "bounce", "शॉकर", "झूला"],
            },
            {
                "code": "SUS-002",
                "name": "Suspension Noise",
                "name_hi": "सस्पेंशन से आवाज़",
                "patterns": [
                    r"(?i)suspension\s*(noise|awaaz|आवाज़|sound)",
                    r"(?i)clunk|rattle.*suspension",
                    r"(?i)khat\s*khat|खट\s*खट",
                    r"(?i)thud.*bump|bump.*thud",
                    r"(?i)noise\s*over\s*bump",
                ],
                "keywords": ["suspension", "clunk", "rattle", "खटखट", "noise"],
            },
            {
                "code": "SUS-003",
                "name": "Strut/Spring Check/Replace",
                "name_hi": "स्ट्रट/स्प्रिंग चेक/बदलना",
                "patterns": [
                    r"(?i)strut",
                    r"(?i)coil\s*spring",
                    r"(?i)spring\s*(broken|weak|sagging)",
                    r"(?i)स्प्रिंग",
                    r"(?i)car\s*(sagging|leaning|tilting)",
                ],
                "keywords": ["strut", "spring", "स्प्रिंग", "coil"],
            },
            {
                "code": "SUS-004",
                "name": "Steering Rack/Column",
                "name_hi": "स्टीयरिंग रैक/कॉलम",
                "patterns": [
                    r"(?i)steering\s*(rack|column|box)",
                    r"(?i)स्टीयरिंग\s*(रैक|कॉलम)",
                    r"(?i)power\s*steering\s*(leak|noise|hard)",
                    r"(?i)steering\s*(hard|stiff|tight|भारी)",
                ],
                "keywords": ["steering", "rack", "स्टीयरिंग", "power steering"],
            },
            {
                "code": "SUS-005",
                "name": "Tie Rod / Ball Joint",
                "name_hi": "टाई रॉड / बॉल जॉइंट",
                "patterns": [
                    r"(?i)tie\s*rod",
                    r"(?i)ball\s*joint",
                    r"(?i)टाई\s*रॉड",
                    r"(?i)बॉल\s*जॉइंट",
                    r"(?i)steering\s*(play|loose|ढीला)",
                ],
                "keywords": ["tie rod", "ball joint", "टाई रॉड", "बॉल जॉइंट"],
            },
        ],
    },

    SubcategoryCode.BATTERY: {
        "name": "Battery",
        "name_hi": "बैटरी",
        "description": "Battery and charging system",
        "default_service_type": ServiceType.REPAIR,
        "display_order": 5,
        "items": [
            {
                "code": "BAT-001",
                "name": "Battery Check/Replace",
                "name_hi": "बैटरी चेक/बदलना",
                "patterns": [
                    r"(?i)battery\s*(dead|weak|low|flat|खराब|कमज़ोर|down)",
                    r"(?i)बैटरी\s*(खराब|कमज़ोर|डाउन|low)",
                    r"(?i)battery\s*(change|replace|new|बदल)",
                    r"(?i)car\s*(not\s*start|won't\s*start)",
                    r"(?i)start\s*nahi|स्टार्ट\s*नहीं",
                    r"(?i)cranking\s*(slow|weak)",
                ],
                "keywords": ["battery", "बैटरी", "dead", "weak", "start nahi"],
            },
            {
                "code": "BAT-002",
                "name": "Alternator Check/Replace",
                "name_hi": "अल्टरनेटर चेक/बदलना",
                "patterns": [
                    r"(?i)alternator",
                    r"(?i)अल्टरनेटर",
                    r"(?i)charging\s*(problem|issue|fail)",
                    r"(?i)battery\s*(not\s*)?charging",
                    r"(?i)dynamo",
                ],
                "keywords": ["alternator", "charging", "अल्टरनेटर", "dynamo"],
            },
            {
                "code": "BAT-003",
                "name": "Battery Terminal Clean/Tighten",
                "name_hi": "बैटरी टर्मिनल साफ/टाइट",
                "patterns": [
                    r"(?i)battery\s*terminal",
                    r"(?i)terminal\s*(corrosion|loose|dirty|साफ|ढीला)",
                    r"(?i)बैटरी\s*टर्मिनल",
                ],
                "keywords": ["terminal", "corrosion", "टर्मिनल"],
            },
        ],
    },

    SubcategoryCode.ENGINE_REPAIR: {
        "name": "Engine Repair",
        "name_hi": "इंजन रिपेयर",
        "description": "Engine major repairs",
        "default_service_type": ServiceType.REPAIR,
        "display_order": 6,
        "items": [
            {
                "code": "ER-001",
                "name": "Engine Overheating",
                "name_hi": "इंजन गरम होना",
                "patterns": [
                    r"(?i)engine\s*(overheat|garam|hot|गरम|ज़्यादा\s*गरम)",
                    r"(?i)इंजन\s*(गरम|ओवरहीट)",
                    r"(?i)temperature\s*(high|warning|light|gauge)",
                    r"(?i)radiator\s*(leak|boil)",
                    r"(?i)coolant\s*(leak|low|कम)",
                ],
                "keywords": ["overheat", "garam", "temperature", "गरम", "radiator"],
            },
            {
                "code": "ER-002",
                "name": "Engine Oil Leak",
                "name_hi": "इंजन ऑयल लीक",
                "patterns": [
                    r"(?i)engine\s*oil\s*leak",
                    r"(?i)oil\s*leak.*engine",
                    r"(?i)तेल\s*रिसाव|tel\s*leak",
                    r"(?i)इंजन.*तेल\s*(लीक|रिसाव)",
                    r"(?i)oil\s*(drip|puddle|stain)",
                ],
                "keywords": ["oil leak", "तेल", "leak", "रिसाव", "drip"],
            },
            {
                "code": "ER-003",
                "name": "Engine Noise",
                "name_hi": "इंजन से आवाज़",
                "patterns": [
                    r"(?i)engine\s*(noise|sound|knock|awaaz|आवाज़)",
                    r"(?i)इंजन.*आवाज़",
                    r"(?i)knock(ing)?.*engine",
                    r"(?i)tick(ing)?.*engine",
                    r"(?i)rattle.*engine",
                ],
                "keywords": ["engine noise", "knock", "tick", "इंजन आवाज़"],
            },
            {
                "code": "ER-004",
                "name": "Engine Misfire",
                "name_hi": "इंजन मिसफायर",
                "patterns": [
                    r"(?i)misfire",
                    r"(?i)मिसफायर",
                    r"(?i)engine\s*(shake|vibrat|hiccup)",
                    r"(?i)rough\s*idle",
                    r"(?i)jerking|झटका",
                ],
                "keywords": ["misfire", "shake", "jerk", "मिसफायर", "झटका"],
            },
            {
                "code": "ER-005",
                "name": "Engine Check Light",
                "name_hi": "इंजन चेक लाइट",
                "patterns": [
                    r"(?i)check\s*engine\s*light",
                    r"(?i)engine\s*light",
                    r"(?i)इंजन\s*लाइट",
                    r"(?i)warning\s*light.*engine",
                    r"(?i)mil\s*light",
                ],
                "keywords": ["check engine", "engine light", "warning light"],
            },
        ],
    },

    SubcategoryCode.TRANSMISSION_REPAIR: {
        "name": "Transmission Repair",
        "name_hi": "ट्रांसमिशन रिपेयर",
        "description": "Gearbox and clutch repairs",
        "default_service_type": ServiceType.REPAIR,
        "display_order": 7,
        "items": [
            {
                "code": "TR-001",
                "name": "Gear Shifting Problem",
                "name_hi": "गियर शिफ्टिंग प्रॉब्लम",
                "patterns": [
                    r"(?i)gear\s*(hard|stuck|problem|shift|जाम|अटक|भारी)",
                    r"(?i)गियर\s*(नहीं|मुश्किल|अटक|भारी|जाम)",
                    r"(?i)transmission\s*(noise|problem|slip)",
                    r"(?i)gear\s*(grind|crunch)",
                    r"(?i)difficult\s*to\s*shift",
                ],
                "keywords": ["gear", "shift", "गियर", "transmission", "stuck"],
            },
            {
                "code": "TR-002",
                "name": "Clutch Problem",
                "name_hi": "क्लच प्रॉब्लम",
                "patterns": [
                    r"(?i)clutch\s*(slip|noise|hard|soft|problem|भारी|हल्का)",
                    r"(?i)क्लच\s*(स्लिप|आवाज़|भारी|हल्का|प्रॉब्लम)",
                    r"(?i)clutch\s*(plate|disc|release)",
                    r"(?i)clutch\s*(judder|shudder|vibrat)",
                ],
                "keywords": ["clutch", "क्लच", "slip", "pressure plate"],
            },
            {
                "code": "TR-003",
                "name": "Transmission Oil Leak",
                "name_hi": "ट्रांसमिशन ऑयल लीक",
                "patterns": [
                    r"(?i)transmission\s*oil\s*leak",
                    r"(?i)gear\s*oil\s*leak",
                    r"(?i)गियर\s*ऑयल\s*(लीक|रिसाव)",
                    r"(?i)gearbox\s*leak",
                ],
                "keywords": ["transmission oil", "gear oil", "गियर ऑयल लीक"],
            },
            {
                "code": "TR-004",
                "name": "Transmission Noise",
                "name_hi": "ट्रांसमिशन से आवाज़",
                "patterns": [
                    r"(?i)transmission\s*(noise|whine|hum)",
                    r"(?i)gearbox\s*(noise|sound|awaaz)",
                    r"(?i)गियरबॉक्स.*आवाज़",
                ],
                "keywords": ["transmission noise", "gearbox noise", "गियरबॉक्स आवाज़"],
            },
        ],
    },

    SubcategoryCode.OTHER_REPAIRS: {
        "name": "Other Repairs",
        "name_hi": "अन्य रिपेयर",
        "description": "Miscellaneous repairs not covered above",
        "default_service_type": ServiceType.REPAIR,
        "display_order": 8,
        "items": [
            {
                "code": "OTH-001",
                "name": "AC / Cooling Problem",
                "name_hi": "AC / कूलिंग प्रॉब्लम",
                "patterns": [
                    r"(?i)ac\s*(not\s*cool|warm|problem|leak|gas)",
                    r"(?i)air\s*condition",
                    r"(?i)एसी\s*(ठंडा\s*नहीं|गरम|प्रॉब्लम)",
                    r"(?i)cooling\s*(not\s*working|problem)",
                    r"(?i)ac\s*(thanda\s*nahi|ठंडा\s*नहीं)",
                ],
                "keywords": ["ac", "cooling", "air condition", "एसी", "ठंडा नहीं"],
            },
            {
                "code": "OTH-002",
                "name": "Electrical Problem",
                "name_hi": "इलेक्ट्रिकल प्रॉब्लम",
                "patterns": [
                    r"(?i)electrical\s*(problem|issue|fault)",
                    r"(?i)wiring\s*(problem|short)",
                    r"(?i)fuse\s*(blown|problem)",
                    r"(?i)light\s*(not\s*working|dim)",
                    r"(?i)इलेक्ट्रिक",
                ],
                "keywords": ["electrical", "wiring", "fuse", "इलेक्ट्रिकल"],
            },
            {
                "code": "OTH-003",
                "name": "Body / Denting / Painting",
                "name_hi": "बॉडी / डेंटिंग / पेंटिंग",
                "patterns": [
                    r"(?i)dent(ing)?",
                    r"(?i)paint(ing)?",
                    r"(?i)scratch",
                    r"(?i)body\s*(damage|repair)",
                    r"(?i)डेंट|पेंट|स्क्रैच",
                ],
                "keywords": ["dent", "paint", "scratch", "body", "डेंट", "पेंट"],
            },
            {
                "code": "OTH-SPECIFY",
                "name": "Other - Specify",
                "name_hi": "अन्य - विवरण दें",
                "patterns": [],  # Catch-all, no specific patterns
                "keywords": [],
                "requires_specify": True,
            },
        ],
    },
}


def get_all_subcategories():
    """Get list of all subcategory configurations."""
    return list(SUBCATEGORY_CONFIG.values())


def get_subcategory_by_code(code: SubcategoryCode):
    """Get subcategory configuration by code."""
    return SUBCATEGORY_CONFIG.get(code)


def get_all_patterns():
    """Get all regex patterns flattened for quick matching."""
    patterns = []
    for subcat_code, subcat_config in SUBCATEGORY_CONFIG.items():
        for item in subcat_config.get("items", []):
            for pattern in item.get("patterns", []):
                patterns.append({
                    "subcategory_code": subcat_code,
                    "item_code": item["code"],
                    "item_name": item["name"],
                    "pattern": pattern,
                })
    return patterns
