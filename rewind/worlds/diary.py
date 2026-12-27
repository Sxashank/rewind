"""Finding a free hour. Diaries overlap, and a booking can't be moved."""
from .base import World

HOURS = range(9, 17)
#        name: hours already taken
DAYS = [
    {"Asha": [9, 10, 13], "Dev": [9, 11, 14], "Meera": [10, 12]},
    {"Asha": [9, 12], "Dev": [10, 11, 15], "Meera": [9, 13]},
    {"Asha": [10, 11], "Dev": [9, 13], "Meera": [9, 12, 15]},
    {"Asha": [9, 10, 11], "Dev": [12, 14], "Meera": [11, 13]},
    {"Asha": [11, 13], "Dev": [9, 10], "Meera": [9, 12, 14]},
    {"Asha": [9], "Dev": [10, 12], "Meera": [11, 13]},
]


class Diary(World):
    name = "diary"
    failure = 0.08
    JOBS = [{"day": i} for i in range(len(DAYS))]
    rules = """You book meetings. Do the job one tool call at a time. Reply with one JSON object and nothing else.
Tools:
{"tool":"read_diary","args":{"person":"..."}}
{"tool":"book","args":{"hour":0}}
{"tool":"tell","args":{"person":"...","hour":0}}
{"tool":"finish","args":{}}
Hours run from 9 to 16. A booking can't be moved. If a tool fails, try it again."""

    def start(self):
        return {"booked": [], "told": []}

    def task(self):
        return "Book the earliest hour when Asha, Dev and Meera are all free, tell each of them the hour, then finish."

    def use(self, tool, args, luck):
        if luck.draw("failure") < self.failure:
            return "Error: the diary did not answer."
        diary, person, hour = DAYS[self.job["day"]], args.get("person"), args.get("hour")
        if tool == "read_diary":
            return f"{person} is busy at: {', '.join(map(str, diary[person]))}." if person in diary else "No such person."
        if tool == "book":
            if hour not in HOURS:
                return "No such hour."
            self.state["booked"].append(hour)
            return f"Booked {hour}."
        if tool == "tell":
            if person not in diary:
                return "No such person."
            self.state["told"].append([person, hour])
            return f"Told {person}."
        return f"Unknown tool {tool}."

    def right(self):
        diary = DAYS[self.job["day"]]
        hour = next(h for h in HOURS if all(h not in busy for busy in diary.values()))
        told = {p for p, _ in self.state["told"]}
        return self.closed and self.state["booked"] == [hour] and told == set(diary) and all(h == hour for _, h in self.state["told"])
