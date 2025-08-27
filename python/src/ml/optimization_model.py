from ..api.models import Process
from typing import List, Dict, Any

def get_optimization_suggestions(process: Process) -> List[Dict[str, Any]]:
    suggestions = []
    
    # Placeholder for AI-driven analysis
    # In a real scenario, this would involve complex ML models analyzing process data
    
    if process.manual_steps > process.automated_steps:
        suggestions.append({
            "suggestion": "Automate manual steps to improve efficiency.",
            "estimated_roi": f"{process.manual_steps * 5}%",
            "impact_score": 0.8, # Placeholder for impact ranking
            "type": "automation_opportunity" # Placeholder for type of suggestion
        })
    if process.description.lower().find("approval") != -1:
        suggestions.append({
            "suggestion": "Streamline the approval workflow.",
            "estimated_roi": "10%",
            "impact_score": 0.6, # Placeholder for impact ranking
            "type": "process_improvement" # Placeholder for type of suggestion
        })
    
    # Sort suggestions by impact_score (descending)
    suggestions.sort(key=lambda x: x.get("impact_score", 0), reverse=True)
    
    return suggestions
