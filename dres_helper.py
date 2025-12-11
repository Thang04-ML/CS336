"""
DRES Submission Helper Functions
Adapted from dres_submit_demo.py for Streamlit integration
"""

import requests
from typing import Dict, Any, Tuple


def get_dres_session_id(base_url: str, session_id: str, username: str, password: str) -> str:
    """Get session ID from manual input or auto-login."""
    if session_id:
        return session_id
    
    if not username or not password:
        raise RuntimeError("No session ID and no credentials provided")
    
    login_url = f"{base_url}/api/v2/login"
    resp = requests.post(login_url, json={"username": username, "password": password}, timeout=10)
    if not resp.ok:
        raise RuntimeError(f"Login failed: HTTP {resp.status_code}")
    
    data = resp.json()
    sid = data.get("sessionId") or data.get("sessionID") or data.get("session_id")
    if not sid:
        raise RuntimeError("Login response missing sessionId")
    return sid


def get_active_evaluation_id(base_url: str, session_id: str) -> str:
    """Get active evaluation ID."""
    url = f"{base_url}/api/v2/client/evaluation/list"
    resp = requests.get(url, params={"session": session_id}, timeout=10)
    if not resp.ok:
        raise RuntimeError(f"Get evaluation list failed: HTTP {resp.status_code}")
    
    evaluations = resp.json()
    active = next((e for e in evaluations if str(e.get("status")).upper() == "ACTIVE"), None)
    if not active:
        raise RuntimeError("No active evaluation found")
    return str(active.get("id"))


def submit_to_dres(video_id: str, frame_id: int, base_url: str, session_id: str, evaluation_id: str, fps: float = 25.0) -> Dict[str, Any]:
    """Submit a frame to DRES."""
    # Convert frame_id to milliseconds
    ms = int((int(frame_id) / fps) * 1000)
    
    body = {
        "answerSets": [{
            "answers": [{
                "mediaItemName": video_id,
                "start": ms,
                "end": ms
            }]
        }]
    }
    
    url = f"{base_url}/api/v2/submit/{evaluation_id}"
    resp = requests.post(url, params={"session": session_id}, json=body, timeout=15)
    
    if not resp.ok:
        raise RuntimeError(f"Submission failed: HTTP {resp.status_code} - {resp.text}")
    
    return resp.json()


def handle_submission(video_id: str, frame_id: int, dres_config: Dict[str, Any]) -> Tuple[bool, str]:
    """Handle DRES submission with proper error handling."""
    try:
        # Get session
        session_id = get_dres_session_id(
            dres_config['base_url'],
            dres_config['session_id'],
            dres_config['username'],
            dres_config['password']
        )
        
        # Get evaluation
        evaluation_id = get_active_evaluation_id(dres_config['base_url'], session_id)
        
        # Submit
        result = submit_to_dres(
            video_id, 
            frame_id, 
            dres_config['base_url'],
            session_id,
            evaluation_id,
            dres_config['fps']
        )
        
        return True, f"✅ Submitted: {video_id} - Frame {frame_id}"
    
    except Exception as e:
        return False, f"❌ Error: {str(e)}"
