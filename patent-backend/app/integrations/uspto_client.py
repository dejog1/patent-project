from typing import List, Dict, Any

def search_automotive_connectors_us(max_results: int = 10) -> List[Dict[str, Any]]:
    """
    Offline stub: vraća hardkodirane demo patente umjesto poziva na USPTO API.
    Kasnije ćemo ovdje opet uključiti pravi httpx poziv kad API key proradi.
    """
    demo = [
        {
            "publication_number": "US20220013983A1",
            "title": "Vehicle data communication cable assembly and system",
            "abstract": "A vehicle data communication cable assembly with optical transmission medium and connectors at each end.",
            "assignee": "MOBIX LABS INC",
            "jurisdiction": "US",
            "publication_date": "2022-01-13",
        },
        {
            "publication_number": "US20190123456A1",
            "title": "Automotive Ethernet connector for in-vehicle networks",
            "abstract": "High-speed automotive Ethernet connector for in-vehicle backbone communication.",
            "assignee": "Example Corp",
            "jurisdiction": "US",
            "publication_date": "2019-05-10",
        },
    ]
    return demo[:max_results]
