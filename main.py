import os
import sys
from datetime import datetime

# Ensure antonLib is discoverable
try:
    import antonLib
except ImportError:
    # Adding common user install path for Python 3.13 on Windows if it exists
    scripts_path = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Packages', 'PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0', 'LocalCache', 'local-packages', 'Python313', 'site-packages')
    if os.path.exists(scripts_path) and scripts_path not in sys.path:
        sys.path.append(scripts_path)
    import antonLib

from requests import request
from lesson import Lesson


class Console:
    def __init__(self):
        pass

    @property
    def time(self) -> str:
        return datetime.now().strftime("%H:%M:%S")

    def toOsColor(self, value: int = 249) -> str:
        return f"\033[38;5;{value}m"

    def doClear(self) -> "Console":
        os.system("cls" if os.name == "nt" else "clear")
        return self

    def write(
        self, label: str, text: str, top_level_color: int = "@gray:"
    ) -> "Console":
        print(
            (
                (
                    f"{top_level_color}[{self.time}] "
                    f"[{label}] "
                    f"{text}{self.toOsColor()}"
                )
            )
            .replace("@red:", self.toOsColor(196))
            .replace("@gray:", self.toOsColor(242))
            .replace("@dark-green:", self.toOsColor(100))
            .replace("@green:", self.toOsColor(46))
            .replace("@yellow:", self.toOsColor(226))
            .replace("@blue:", self.toOsColor(33))
            .replace("@pink:", self.toOsColor(201))
        )
        return self

    def writeDeath(self, text: str, top_level_color: int = "@red:") -> "Console":
        print(
            (f"{top_level_color}{text}{self.toOsColor()}")
            .replace("@red:", self.toOsColor(196))
            .replace("@gray:", self.toOsColor(242))
            .replace("@dark-green:", self.toOsColor(100))
            .replace("@green:", self.toOsColor(46))
            .replace("@yellow:", self.toOsColor(226))
            .replace("@blue:", self.toOsColor(33))
            .replace("@pink:", self.toOsColor(201))
        )
        return self

    def inp(self, text: str, top_level_color: int = "@gray:") -> "Console":
        return input(
            (
                (
                    f"{top_level_color}[{self.time}] "
                    f"[Input] "
                    f"{text}{self.toOsColor()}"
                )
            )
            .replace("@red:", self.toOsColor(196))
            .replace("@gray:", self.toOsColor(242))
            .replace("@dark-green:", self.toOsColor(100))
            .replace("@green:", self.toOsColor(46))
            .replace("@yellow:", self.toOsColor(226))
            .replace("@blue:", self.toOsColor(33))
            .replace("@pink:", self.toOsColor(201))
        )


def main() -> None:
    loginCode = console.inp("Anton Login Code (leave empty to skip): ", top_level_color="@yellow:")
    session = None
    if loginCode:
        try:
            session = antonLib.loginWithCode(loginCode)
            console.write("Auth", f"Logged in as @green:{session.displayName}")
        except Exception as e:
            console.write("Auth", f"Login failed: {e}", top_level_color="@red:")

    while 1:
        lessonUrl = console.inp("Lesson URL: ", top_level_color="@pink:")
        if not lessonUrl:
            continue
        try:
            req = request("GET", lessonUrl)
            lessonJson = req.json()
        except:
            console.write("Error", "Invalid URL.", top_level_color="@red:")
            continue
        lesson: Lesson = Lesson(lessonJson)
        console.write(
            "Autocomplete",
            f"Found lesson @red:{lesson.puid} @gray:of type {lesson.type}: {lesson.title}. Topic: {lesson.topic}. Block: {lesson.block}.",
        )

        console.writeDeath(
            f"\n\n{'-'*5} LESSON RESULT ({lesson.puid}) {'-'*5}",
            top_level_color="@gray:",
        )
        solvedTrainers = lesson.solveAll().trainers
        for i in range(len(solvedTrainers)):
            if solvedTrainers[i].isUnknownType:
                console.writeDeath(
                    f"{i+1}) Can't solve trainer of unknown type {solvedTrainers[i].type}.",
                    top_level_color="@red:",
                )
            elif solvedTrainers[i].isNecessary:
                console.writeDeath(
                    f"{i+1}) {'     @green:     '.join(['{}{}'.format(package.get('furtherInstruction'), package.get('solution')) for package in solvedTrainers[i].solutions if package.get('solution')])}",
                    top_level_color="@green:",
                )
            else:
                console.writeDeath(
                    f"{i+1}) Unnecessary trainer of type {solvedTrainers[i].type} ignored.",
                    top_level_color="@red:",
                )
        
        if session:
            try:
                # Use the hardcoded deviceLogId from antonLib
                # Using a random one causes authError because the authToken is tied to the ID
                deviceLogId = "D-2V4Z-aUdJ9leOB2RDiXu8jR0N9Hfefaz"
                
                # Fix antonLib's headers
                if "Host" in antonLib.headers:
                    del antonLib.headers["Host"]

                success_count = 0
                for i, trainer in enumerate(solvedTrainers):
                    # Variation for individual trainers
                    trainer_variations = [
                        {"params": {"levelId": lesson.puid, "trainerIndex": i, "results": {"progress": 1.0, "score": 100, "timeSpent": 10}}},
                        {"params": {"levelPuid": lesson.puid, "trainerIndex": i, "results": {"progress": 1, "stars": 3, "score": 100}}},
                        {"params": {"puid": lesson.puid, "index": i, "results": {"progress": 1.0, "stars": 3}}}
                    ]
                    
                    for trainer_data in trainer_variations:
                        success = False
                        for sub in ["d-apis-db", "b-apis-db", "f-apis-db"]:
                            url = f"https://{sub}.anton.app/?p=trainer/setResults/set"
                            try:
                                payload = {
                                    "deviceLogId": deviceLogId,
                                    "isDebug": False,
                                    "useAuthToken": True,
                                    "authToken": session.authToken,
                                    "logId": session.logId,
                                    "path": "/../server-apis-db2/apis/trainer/setResults/set",
                                    **trainer_data
                                }
                                res = requests.post(url, headers=antonLib.headers, data=json.dumps(payload))
                                res_json = res.json()
                                if res_json.get("status") == "ok":
                                    success = True
                                    break
                            except:
                                continue
                        if success:
                            success_count += 1
                            break

                # We try even more variations
                lessonPath = lessonJson.get("path", "")
                shortPuid = lesson.puid.split("/")[-1] if "/" in lesson.puid else lesson.puid
                
                lesson_variations = [
                    # Var 1: Results as list (common in some internal APIs)
                    {"endpoint": "level/setResults/set", "params": {"levelId": lesson.puid, "results": [{"progress": 1.0, "stars": 3, "duration": 120, "completed": True}]}},
                    # Var 2: Using 'duration' and short PUID
                    {"endpoint": "level/setResults/set", "params": {"levelId": shortPuid, "results": {"progress": 1.0, "stars": 3, "duration": 120, "completed": True}}},
                    # Var 3: Different endpoint: level/finishExercise/finish
                    {"endpoint": "level/finishExercise/finish", "params": {"levelId": lesson.puid, "results": {"progress": 1.0, "stars": 3, "duration": 120}}},
                    # Var 4: Variations with score and trophies
                    {"endpoint": "level/setResults/set", "params": {"levelId": lesson.puid, "results": {"progress": 1.0, "stars": 3, "trophy": True, "score": 100}}},
                    # Var 5: Top level ID fields
                    {"endpoint": "level/setResults/set", "params": {"id": lesson.puid, "results": {"progress": 1.0, "stars": 3}}},
                ]
                
                lesson_success = False
                for variation in lesson_variations:
                    endpoint = variation.pop("endpoint")
                    for sub in ["d-apis-db", "b-apis-db", "f-apis-db"]:
                        url = f"https://{sub}.anton.app/?p={endpoint}"
                        try:
                            payload = {
                                "deviceLogId": deviceLogId,
                                "isDebug": False,
                                "useAuthToken": True,
                                "authToken": session.authToken,
                                "logId": session.logId,
                                "path": f"/../server-apis-db2/apis/{endpoint}",
                                **variation
                            }
                            res = requests.post(url, headers=antonLib.headers, data=json.dumps(payload))
                            res_json = res.json()
                            if res_json.get("status") == "ok":
                                lesson_success = True
                                console.write("Success", f"Lesson @green:{lesson.puid} @blue:submitted! (Endpoint: {endpoint}, Sub: {sub})", top_level_color="@green:")
                                break
                        except:
                            continue
                    if lesson_success:
                        break
                
                if not lesson_success:
                    # One last attempt: maybe the endpoint is level/set/set?
                    try:
                        url = "https://d-apis-db.anton.app/?p=level/set/set"
                        payload = {
                            "deviceLogId": deviceLogId, "isDebug": False, "useAuthToken": True,
                            "authToken": session.authToken, "logId": session.logId,
                            "path": "/../server-apis-db2/apis/level/set/set",
                            "params": {"levelId": lesson.puid, "results": {"progress": 1.0, "stars": 3}}
                        }
                        res = requests.post(url, headers=antonLib.headers, data=json.dumps(payload))
                        if res.json().get("status") == "ok":
                            lesson_success = True
                            console.write("Success", f"Lesson @green:{lesson.puid} @blue:submitted via level/set/set!", top_level_color="@green:")
                    except:
                        pass
                
                if not lesson_success:
                    console.write("Error", "All lesson submission variations failed. The API might have changed recently.", top_level_color="@red:")

            except Exception as e:
                console.write("Error", f"Failed to submit results: {e}", top_level_color="@red:")

        console.writeDeath(
            f"{'-'*42}\n\n",
            top_level_color="@gray:",
        )


if __name__ == "__main__":
    console = Console()
    console.doClear()
    os.system("title anton.app@autocompleter")
    console.write("Init", "kekkin-anton.app-autocomplete @red:@0.0.1")
    main()
