import requests
import json
from datetime import datetime

# --- Configuration ---
BASE_URL = "http://127.0.0.1:8000"
API_KEY = "your-super-secret-api-key" # Replace with your actual API key if changed in main.py

HEADERS = {
    "Content-Type": "application/json",
    "X-API-Key": API_KEY
}

# --- Helper function to make API calls ---
def make_api_call(method, endpoint, data=None, headers=None, files=None):
    url = f"{BASE_URL}{endpoint}"
    print(f"\n--- Making {method} request to {url} ---")
    try:
        if files:
            # For file uploads, requests handles Content-Type automatically
            response = requests.request(method, url, headers={"X-API-Key": API_KEY}, files=files)
        else:
            response = requests.request(method, url, headers=headers, json=data)
        response.raise_for_status() # Raise an exception for HTTP errors (4xx or 5xx)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.json()
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP error occurred: {http_err}")
        print(f"Response: {response.text}")
    except requests.exceptions.ConnectionError as conn_err:
        print(f"Connection error occurred: {conn_err}. Is the FastAPI server running at {BASE_URL}?")
    except requests.exceptions.Timeout as timeout_err:
        print(f"Timeout error occurred: {timeout_err}")
    except requests.exceptions.RequestException as req_err:
        print(f"An unexpected error occurred: {req_err}")
    return None

# --- Main execution ---
if __name__ == "__main__":
    print("--- Demonstrating ProcessPilot API Consumption ---")
    print("Ensure the FastAPI server is running (uvicorn src.api.main:app --reload)")
    print("Ensure 'requests' library is installed (pip install requests)")

    # 1. Create a Process
    print("\n--- 1. Creating a new Process ---")
    process_data = {
        "name": "Automated Invoice Approval",
        "description": "Process for automated invoice approval using AI.",
        "owner": "Finance Automation Team",
        "stakeholders": ["Accounts Payable", "Vendors"],
        "version": "1.0.0",
        "last_updated": datetime.now().isoformat(),
        "manual_steps": 1,
        "automated_steps": 4
    }
    created_process = make_api_call("POST", "/processes", data=process_data, headers=HEADERS)
    process_id = None
    if created_process:
        process_id = created_process.get("id")
        print(f"Created Process ID: {process_id}")

    if process_id:
        # 2. Get all Processes
        print("\n--- 2. Getting all Processes ---")
        make_api_call("GET", "/processes", headers=HEADERS)

        # 3. Create Process Steps
        print(f"\n--- 3. Creating steps for Process ID: {process_id} ---")
        step1_data = {
            "step_number": 1,
            "description": "Invoice received and scanned",
            "step_type": "automated",
            "system": "Document Management System",
            "duration_seconds": 10.5,
            "owner": "System",
            "is_exception_path": False
        }
        make_api_call("POST", f"/processes/{process_id}/steps", data=step1_data, headers=HEADERS)

        step2_data = {
            "step_number": 2,
            "description": "AI extracts invoice data",
            "step_type": "automated",
            "system": "AI-OCR Service",
            "duration_seconds": 30.0,
            "owner": "AI Model",
            "is_exception_path": False
        }
        make_api_call("POST", f"/processes/{process_id}/steps", data=step2_data, headers=HEADERS)

        # 4. Get Process Documentation
        print(f"\n--- 4. Getting documentation for Process ID: {process_id} ---")
        make_api_call("GET", f"/processes/{process_id}/documentation", headers=HEADERS)

        # 5. Record a Metric
        print(f"\n--- 5. Recording a metric for Process ID: {process_id} ---")
        metric_data = {
            "process_id": process_id,
            "metric_name": "average_completion_time",
            "metric_value": 120.5,
            "timestamp": datetime.now().isoformat(),
            "metric_type": "process"
        }
        make_api_call("POST", "/metrics/record", data=metric_data, headers=HEADERS)

        # 6. Get Optimization Suggestions
        print(f"\n--- 6. Getting optimization suggestions for Process ID: {process_id} ---")
        make_api_call("GET", f"/processes/{process_id}/optimization-suggestions", headers=HEADERS)

        # 7. Get Process Prediction
        print(f"\n--- 7. Getting process prediction for Process ID: {process_id} ---")
        make_api_call("GET", f"/processes/{process_id}/predict-outcome", headers=HEADERS)

        # 8. Trigger RPA (simulated)
        print(f"\n--- 8. Triggering RPA for Process ID: {process_id} ---")
        make_api_call("POST", f"/processes/{process_id}/trigger-rpa", headers=HEADERS)

        # 9. Upload Process Data (demonstrates file upload)
        print("\n--- 9. Uploading process data from a file ---")
        # Create a dummy JSON file for upload
        dummy_file_content = [
            {
                "name": "Dummy Process from Upload",
                "description": "This process was uploaded via the API.",
                "owner": "Uploader Script",
                "stakeholders": [],
                "version": "1.0.0",
                "last_updated": datetime.now().isoformat(),
                "manual_steps": 1,
                "automated_steps": 1,
                "steps": [
                    {
                        "step_number": 1,
                        "description": "Uploaded step 1",
                        "step_type": "manual",
                        "system": "Upload System",
                        "duration_seconds": 10.0,
                        "owner": "Script",
                        "is_exception_path": False
                    }
                ]
            }
        ]
        with open("temp_upload_data.json", "w") as f:
            json.dump(dummy_file_content, f, indent=2)
        
        with open("temp_upload_data.json", "rb") as f:
            files = {'file': f}
            make_api_call("POST", "/upload-process-data", files=files)
        
        # Clean up dummy file
        import os
        os.remove("temp_upload_data.json")

    else:
        print("Failed to create a process, cannot proceed with further tests.")

    print("\n--- API Consumption Demonstration Complete ---")
