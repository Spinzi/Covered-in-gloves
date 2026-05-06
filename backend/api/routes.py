from backend.core.query import Query
from backend.core.auth import AuthManager
from backend.core.logic import validate_day, validate_question_ans, validate_question_def
from datetime import datetime, timezone
from backend.core.storage import check_date_format
#
# STANDARD RESPONSE FORMAT (WebSocket)
#
# Every response MUST follow this structure:
#
# {
#     "status": "ok" | "error",
#     "action": "<string>",          # optional: what was executed
#     "data": {},                    # main payload (only on success)
#     "error": {                    # only on error
#         "code": "<string>",
#         "message": "<string>"
#     },
#     "meta": {                     # optional debugging / info
#         "timestamp": "<iso8601>",
#         "version": 1
#     }
# }
#
# RULES:
# - NEVER return raw data directly
# - ALWAYS wrap inside this structure
# - "data" must always exist on success (even if empty {})
# - "error" must always exist on failure
# - "status" is the ONLY required decision field for frontend
#

def get_meta():
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": 1
    }

ERRORS = {
    "MISSING_PASSWORD": {
        "http": 400,
        "message": "Missing password."
    },
    "WRONG_PASSWORD": {
        "http": 401,
        "message": "Incorrect password."
    },
    "UNAUTHORIZED_TOKEN": {
        "http": 401,
        "message": "Unauthorized token."
    },
    "BAD_REQUEST_DAY_NON_EXISTENT_OR_WRONG_TYPE": {
        "http": 400,
        "message": "Day is missing or invalid type."
    },
    "BAD_REQUEST_WRONG_DATE_FORMAT": {
        "http": 400,
        "message": "Wrong date format."
    },
    "BAD_REQUEST_WRONG_DAY_FORMAT": {
        "http": 400,
        "message": "Wrong day format."
    },
    "RESOURCE_NOT_FOUND_OR_UNKNOWN_ERROR": {
        "http": 404,
        "message": "Resource not found."
    }
}

def call_err(code, action="unknown"):
    err = ERRORS.get(code)

    if err is None:
        err = {
            "http": 500,
            "message": "Unknown error."
        }

    return {
        "status": "error",
        "action": action,
        "error": {
            "code": code,
            "http": err["http"],
            "message": err["message"]
        },
        "meta": get_meta()
    }

class Routes:
    def __init__(self):
        self.auth = AuthManager()
        self.query = None
        print("Starting routes")
    
    def test(self, data):
        return {
            "status":"ok",
            "action":"test",
            "data":{
                "received_message": data,
                "reply_message":"Yo, this shit is working, shit good :like_emoji:",
            },
            "meta":get_meta()
        }
    
    def login(self, data):
        if not isinstance(data["password"], str):
            return call_err("MISSING_PASSWORD", action="login")
        result = self.auth.login(data["password"])

        if isinstance(result, dict): 

            if self.query == None:
                self.query = Query(result["key"])
                print("Initialized the query with the key.")
            else:
                print("Query already initialized, skipping initialization.")

            return {
                "status":"ok",
                "action":"login",
                "data":{
                    "token": result["token"],
                },
                "meta":get_meta()
            }
        else:
            print("Result of login was not a dict.")
            print(result)
            return call_err("WRONG_PASSWORD", action="login")
    
    def get_day(self, data):
        if not isinstance(data["token"], str):
            return call_err("UNAUTHORIZED_TOKEN", action="get_day")
        
        if not self.auth.check_token(data["token"]):
            return call_err("UNAUTHORIZED_TOKEN", action="get_day")
        
        if not isinstance(data["date"], str):
            return call_err("BAD_REQUEST_DAY_NON_EXISTENT_OR_WRONG_TYPE", action="get_day")

        if not check_date_format(data["date"]):
            return call_err("BAD_REQUEST_WRONG_DATE_FORMAT", action="get_day")
        
        d = self.query.load_day(data["date"])
        
        if d != None:
            return {
                "status":"ok",
                "action":"get_day",
                "data":{
                    "day":d
                },
                "meta":get_meta()
            }
        else:
            return call_err("RESOURCE_NOT_FOUND_OR_UNKNOWN_ERROR", action="get_day")
        
    def set_day(self, data):
        if not isinstance(data["token"], str):
            return call_err("UNAUTHORIZED_TOKEN", action="get_day")
        
        if not self.auth.check_token(data["token"]):
            return call_err("UNAUTHORIZED_TOKEN", action="get_day")

        if not isinstance(data["day"], dict):
            return call_err("BAD_REQUEST_WRONG_DAY_FORMAT", action="set_day")

        q = self.query.get_questions()

        if validate_day(data["day"], q) == False:
            return call_err("BAD_REQUEST_WRONG_DAY_FORMAT", action="set_day")
        
        self.query.save_day(data["day"]["date"], data["day"])

        return {
            "status":"ok",
            "action":"set_day",
            "data":{
                "message":f"Saved day {data['day']['date']} succesfully.",
            },
            "meta": get_meta()
        }

    
