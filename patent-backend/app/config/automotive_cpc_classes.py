"""
automotive_cpc_classes.py

Centralni config za sve CPC klase vezane za automotive data connectivity.
Koristi se u USPTO i EPO pretragama.

Struktura:
  - physical_connectors   → fizički konektori (H01R)
  - network_protocols     → CAN, LIN, Ethernet, FlexRay (H04L, B60R)
  - v2x_autonomous        → V2V, V2I, V2X, ADAS (H04W, G08G, B60W)
  - diagnostics_obd       → OBD, remote diagnostics (G07C, B60W)
  - infotainment          → telematics, navigation, HMI (G01C, H04L, B60R)
  - ev_charging           → EV konektori i protokoli (B60L, H02J, H01R)
  - wireless_short_range  → Bluetooth, NFC, RFID (H04W, H04B, G06K)
  - industrial_iot        → IoT, M2M, industrial automation (G16Y, H04W, G05B)
"""

from typing import Dict, List

# ---------------------------------------------------------------------------
# PRIMARNE klase — visoka relevantnost za automotive data connectivity
# ---------------------------------------------------------------------------

PHYSICAL_CONNECTORS: List[str] = [
    "H01R13/62",    # connectors adapted for specific use (automotive)
    "H01R13/6205",  # automotive multi-pin connectors
    "H01R13/6275",  # sealed/waterproof automotive connectors
    "H01R13/6294",  # EV charging plug/socket
    "H01R13/629",   # connectors with coupling lock
    "H01R24/64",    # high-speed differential pair connectors
    "H01R31/06",    # multipoint connectors for vehicles
    "H01R43/00",    # connector manufacturing processes
    "H01R2201/26",  # CPC indexing code — automotive use
    "H01R12/72",    # connectors for PCB/vehicle harness
]

NETWORK_PROTOCOLS: List[str] = [
    "H04L12/40",    # CAN bus (Controller Area Network) — KLJUČNO
    "H04L12/4035",  # CAN FD (Flexible Data Rate)
    "H04L12/403",   # CAN protocol specifics
    "H04L12/4604",  # Automotive Ethernet (100BASE-T1, BroadR-Reach)
    "H04L12/42",    # LIN bus (Local Interconnect Network)
    "H04L12/419",   # FlexRay protocol
    "H04L12/46",    # Bridging/interconnection of networks (gateway)
    "B60R16/0231",  # vehicle data bus / electric circuits (najvažniji B60R)
    "B60R16/023",   # on-board electric networks (backbone)
    "B60R16/027",   # bus system in vehicle
    "G08C19/02",    # vehicle telemetry transmission
    "H04L25/0272",  # differential signaling for automotive
]

V2X_AUTONOMOUS: List[str] = [
    "H04W4/40",     # automotive wireless services — KLJUČNO
    "H04W4/44",     # V2X, V2I protocols
    "H04W4/46",     # fleet/telematics communication
    "G08G1/0967",   # V2V (Vehicle-to-Vehicle)
    "G08G1/096",    # vehicle communication systems
    "B60W40/02",    # vehicle state estimation via connectivity
    "B60W50/0098",  # V2X communication
    "H04L67/12",    # remote vehicle diagnostics (cloud/IoT)
    "H04W84/18",    # vehicular ad-hoc networks (VANET)
]

DIAGNOSTICS_OBD: List[str] = [
    "G07C5/008",    # vehicle data recording/diagnostics
    "G07C5/0841",   # OBD data connectivity
    "G07C5/085",    # remote vehicle monitoring
    "B60W50/02",    # fault detection via data links
    "B60R16/0235",  # diagnostic connector port
    "H04L41/00",    # network management (remote diagnostics)
    "H04L67/52",    # telematics data services
]

INFOTAINMENT_TELEMATICS: List[str] = [
    "G01C21/30",    # navigation/map connectivity
    "B60R11/02",    # in-vehicle multimedia systems
    "H04M1/72502",  # hands-free / vehicle phone integration
    "B60R11/04",    # display/screen connectors in vehicles
    "G08G1/0969",   # vehicle-to-infrastructure (V2I)
    "H04L67/10",    # cloud computing protocols (connected car)
]

EV_CHARGING: List[str] = [
    "B60L53/14",    # EV charging connectors — KLJUČNO
    "B60L53/16",    # charging communication protocols (ISO 15118)
    "B60L53/18",    # wireless/inductive charging
    "B60L53/66",    # combined charging systems (CCS)
    "H02J7/00",     # battery charging circuits
    "H01R13/6294",  # EV charging plug/socket (duplikat iz physical, ali važno)
    "B60L55/00",    # EV power management connectivity
]

WIRELESS_SHORT_RANGE: List[str] = [
    "H04W4/80",     # Bluetooth/BLE services
    "H04B5/00",     # NFC/inductive transmission
    "G06K7/10",     # RFID readers
    "G06K19/07",    # RFID tags (vehicle ID)
    "H04W76/10",    # connection establishment (Bluetooth pairing)
    "H04W12/50",    # wireless security for automotive
]

INDUSTRIAL_IOT: List[str] = [
    "G16Y10/40",    # IoT for transport/automotive
    "G16Y20/20",    # IoT sensor connectivity
    "H04W4/70",     # IoT machine-to-machine (M2M)
    "G05B19/418",   # industrial control connectivity
    "G08C17/02",    # telemetry/remote control via radio
]

# ---------------------------------------------------------------------------
# SEKUNDARNE klase — srednja relevantnost
# ---------------------------------------------------------------------------

SECONDARY_SIGNAL_INTEGRITY: List[str] = [
    "H04L25/02",    # baseband — signal conditioning
    "H04B3/00",     # line transmission (twisted pair, coax)
    "H04B10/00",    # optical fibre transmission (MOST bus)
    "H04J14/00",    # optical multiplex (automotive fibre optics)
    "H05K1/02",     # PCB connectivity / harness integration
]

SECONDARY_SECURITY: List[str] = [
    "H04L63/00",    # network security architecture
    "H04L9/32",     # authentication protocols (vehicle HSM)
    "H04W12/00",    # wireless security
    "G06F21/44",    # device authentication
]

# ---------------------------------------------------------------------------
# MASTER DICT — svi profili
# ---------------------------------------------------------------------------

ALL_AUTOMOTIVE_CPC: Dict[str, List[str]] = {
    "physical_connectors": PHYSICAL_CONNECTORS,
    "network_protocols": NETWORK_PROTOCOLS,
    "v2x_autonomous": V2X_AUTONOMOUS,
    "diagnostics_obd": DIAGNOSTICS_OBD,
    "infotainment_telematics": INFOTAINMENT_TELEMATICS,
    "ev_charging": EV_CHARGING,
    "wireless_short_range": WIRELESS_SHORT_RANGE,
    "industrial_iot": INDUSTRIAL_IOT,
    "secondary_signal_integrity": SECONDARY_SIGNAL_INTEGRITY,
    "secondary_security": SECONDARY_SECURITY,
}

# ---------------------------------------------------------------------------
# PREDEFINIRAN PROFILI ZA PRETRAGU
# ---------------------------------------------------------------------------

SEARCH_PROFILES: Dict[str, List[str]] = {

    # Samo fizički konektori (H01R)
    "connectors_only": PHYSICAL_CONNECTORS,

    # CAN/LIN/Ethernet protokoli + konektori
    "can_bus": NETWORK_PROTOCOLS + PHYSICAL_CONNECTORS,

    # EV punjenje i komunikacijski protokoli
    "ev_focus": EV_CHARGING + PHYSICAL_CONNECTORS,

    # Autonomna vožnja i V2X
    "autonomous_v2x": V2X_AUTONOMOUS + NETWORK_PROTOCOLS,

    # OBD + dijagnostika
    "diagnostics": DIAGNOSTICS_OBD + NETWORK_PROTOCOLS,

    # Sve primarne klase (preporučeno za opću pretragu)
    "full_automotive": (
        PHYSICAL_CONNECTORS
        + NETWORK_PROTOCOLS
        + V2X_AUTONOMOUS
        + DIAGNOSTICS_OBD
        + INFOTAINMENT_TELEMATICS
        + EV_CHARGING
        + WIRELESS_SHORT_RANGE
        + INDUSTRIAL_IOT
    ),

    # Sve klase uključujući sekundarne (maksimalna pokrivenost)
    "exhaustive": list({
        code
        for codes in ALL_AUTOMOTIVE_CPC.values()
        for code in codes
    }),
}


def get_top_level_codes(profile: str = "full_automotive") -> List[str]:
    """
    Vraća listu unikatnih top-level CPC kodova (npr. H01R, H04L, B60R)
    za zadani profil. Korisno za PatentsView _begins query.
    """
    codes = SEARCH_PROFILES.get(profile, SEARCH_PROFILES["full_automotive"])
    top_level = set()
    for code in codes:
        # uzmi prvih 4 znaka (npr. H01R iz H01R13/62)
        top_level.add(code[:4])
    return sorted(top_level)


def get_cpc_for_epo_cql(profile: str = "full_automotive", max_codes: int = 20) -> str:
    """
    Gradi EPO OPS CQL string za CPC filtriranje.
    Primjer: 'cpc="H01R13/62" OR cpc="H04L12/40" OR ...'
    OPS prima i kratke kodove (npr. cpc="H01R") za pretragu cijele klase.
    """
    codes = SEARCH_PROFILES.get(profile, SEARCH_PROFILES["full_automotive"])
    # dedupliciraj i ograniči na max_codes
    unique = list(dict.fromkeys(codes))[:max_codes]
    parts = [f'cpc="{code}"' for code in unique]
    return " OR ".join(parts)


def get_cpc_for_patentsview(profile: str = "full_automotive") -> List[dict]:
    """
    Gradi PatentsView _or query fragment za CPC filtriranje.
    Koristi _begins na cpc_at_issue.cpc_subgroup_id.
    """
    codes = SEARCH_PROFILES.get(profile, SEARCH_PROFILES["full_automotive"])
    unique = list(dict.fromkeys(codes))
    return [{"_begins": {"cpc_at_issue.cpc_subgroup_id": code}} for code in unique]


# ---------------------------------------------------------------------------
# Brzi pregled (python automotive_cpc_classes.py)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    total = len(SEARCH_PROFILES["full_automotive"])
    exhaustive = len(SEARCH_PROFILES["exhaustive"])
    print(f"Full automotive profile  : {total} CPC codes")
    print(f"Exhaustive profile       : {exhaustive} CPC codes")
    print(f"Top-level codes          : {get_top_level_codes()}")
    print(f"\nEPO CQL sample (first 3 codes):")
    print(get_cpc_for_epo_cql(max_codes=3))