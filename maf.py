import random
import time

NAMES = ["Haymitch", "Maysilee","Lou Lou","Louella","Wyatt","Snow","Plutarch","Silka","Wellie","Panache"]
DELAY = 0.6  # seconds between messages (set to 0 for instant)

# NAMED AI PLAYSTYLES

DEFAULT = {"talk": 0.7, "nerve": 0.9, "follow": 0.6, "doubt": 1.8, "grudge": 1.0,
           "lines": ["My money is on {}.", "Can {} explain themselves?"]}

def style(**changes):
    return {**DEFAULT, **changes}

STYLES = {
    "Panache":  style(talk=0.95, nerve=0.5, lines=["It's {}. Obviously!"]),           # hothead
    "Louella": style(talk=0.4, nerve=1.4, doubt=2.2, lines=["Maybe {}? Not sure."]), # cautious
    "Lou Lou":  style(follow=1.5, lines=["I agree, {} seems off."]),                  # follower
    "Wellie":  style(follow=1.75, lines=["I agree, {} seems off."]),                  # follower
    "Snow":   style(grudge=3.0, lines=["I haven't forgotten about you, {}."]),      # holds grudges
    "Maysilee":  style(follow=0.0, lines=["Think for yourselves. Look at {}."]),       # independent
    "Wyatt": style(follow=0.15, lines=["Think for yourselves. Look at {}."]), # mostly independent
    "Silka":  style(doubt=1.2, lines=["Vote {} out, just in case."]),               # harsh judge
    "Haymitch": style(grudge=1.5,follow=0.0), # haymitch
    "Plutarch": style(nerve=0.0) # not nervous at all
}


def say(text=""):
    print(text)
    time.sleep(DELAY)

# general choose 
def choose(prompt, options):
    """Numbered menu. Returns the chosen item."""
    print(f"\n{prompt}")
    for i, option in enumerate(options, 1):
        print(f"  {i}. {option}")
    while True:
        answer = input("> ").strip()
        if answer.isdecimal() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1]
        print("Type one of the numbers above.")


class Player: # PLAYER SPECIFIC INFO
    def __init__(self, name, role, human=False):
        self.name, self.role, self.human = name, role, human
        self.alive = True
        self.suspicion = {}    # how much this AI suspects each other player
        self.checked = {}      # sheriff only: player -> is mafia
        self.last_saved = None  # doctor only
        self.style = STYLES.get(name, DEFAULT)

    def __str__(self):
        return self.name


class Game: # PUBLIC INFO
    def __init__(self, size, your_name): #initialises thing
        roles = ["Mafia", "Doctor", "Sheriff", "Jester"] + ["Civilian"] * (size - 4)
        random.shuffle(roles),
        names = random.sample([n for n in NAMES if n.lower() != your_name.lower()], size - 1)
        self.players = [Player(your_name, roles[0], True)]
        self.players += [Player(n, r) for n, r in zip(names, roles[1:])]
        random.shuffle(self.players)
        self.you = next(p for p in self.players if p.human)
        for p in self.players:
            p.suspicion = {q: random.random() for q in self.players if q is not p}
        self.claims = []  # (claimer, target, is_mafia) public sheriff claims
        self.accusations = []  # (accuser, target)
        self.jester_won = False # self explanatory
        self.liars = set()
        self.history = []        # readable log of votes
        self.guilty_record = []  # (voter, accused)

    def alive(self, exclude=None):
        return [p for p in self.players if p.alive and p is not exclude]

    def winner(self):
        mafia = sum(p.role == "Mafia" for p in self.alive())
        if mafia == 0:
            return "The TOWN wins!"
        if mafia >= len(self.alive()) - mafia:
            return "The MAFIA wins!"
        if self.jester_won:
            return "JESTER WINS LMAO"
        return None

    # ---------- AI helpers ----------
    def shift(self, target, amount, speaker=None):
        """Change how much every AI suspects the target."""
        for p in self.alive(target):
            if p is speaker:
                continue
            trust = 1.0
            if speaker and p.suspicion.get(speaker, 0) > 2:
                trust = 0.3
            p.suspicion[target] += amount * trust

    def top_suspect(self, p, options):
        if p.role == "Sheriff":
            found = [q for q in options if p.checked.get(q)]
            if found:
                return found[0]
            options = [q for q in options if q not in p.checked] or options
        return max(options, key=lambda q: p.suspicion[q] + random.random() * 0.5)

    def claimers(self):
        return [c for c, _, _ in self.claims if c.alive and c not in self.liars]

    # ---------- Night ----------
    def night(self):
        say("\n========== NIGHT ==========\nEveryone closes their eyes...")
        kill = save = None
        for p in self.alive():
            others = self.alive(p)
            if p.role == "Mafia":
                if p.human:
                    kill = choose("Who do you want to kill?", others)
                else:
                    threats = [c for c in self.claimers() if c is not p]
                    accusers = [a for a, t in self.accusations if t is p and a.alive]
                    if threats and random.random() < 0.8:
                        kill = random.choice(threats)
                    else:
                        pool = [q for q in others + accusers if q not in self.liars]
                        kill = random.choice(pool or others)
            elif p.role == "Doctor":
                options = [q for q in self.alive() if q is not p.last_saved]
                if p.human:
                    save = choose("Who do you want to save?", options)
                else:
                    threats = [c for c in self.claimers() if c in options]
                    if threats and random.random() < 0.7:
                        save = random.choice(threats)
                    else:
                        save = p if p in options and random.random() < 0.3 else random.choice(options)
                p.last_saved = save
            elif p.role == "Sheriff":
                unchecked = [q for q in others if q not in p.checked]
                if not unchecked:
                    continue
                if p.human:
                    target = choose("Who do you want to investigate?", unchecked)
                else:
                    target = self.top_suspect(p, unchecked)
                guilty = target.role == "Mafia"
                p.checked[target] = guilty
                p.suspicion[target] += 10 if guilty else -5
                if p.human:
                    say(f"*** {target} is {'SUSPICIOUS' if guilty else 'INNOCENT'} ***")

        say("\n========== MORNING ==========")
        if kill and kill is not save:
            self.eliminate(kill, "was killed in the night")
        else:
            say("Nobody died last night!")

    def eliminate(self, victim, how):
        victim.alive = False
        say(f"{victim} {how}. They were the {victim.role.upper()}.")
        if victim.human:
            say("You're out! You can watch the rest of the game.")
        # A revealed role tells the town which sheriff claims to believe
        for claimer, target, guilty in self.claims:
            if claimer is victim and target.alive:
                if victim.role == "Sheriff":
                    self.shift(target, 8 if guilty else -8)
                else:
                    self.shift(target, -3 if guilty else 1)
        if victim.role == "Mafia":
            for accuser, target in self.accusations:
                if target is victim and accuser.alive:
                    self.shift(accuser, -1)
        for claimer, target, guilty in self.claims:
            if target is victim and claimer.alive and guilty != (victim.role == "Mafia"):
                if claimer not in self.liars:
                    self.liars.add(claimer)
                    self.shift(claimer, 4)
                    say(f"People are giving {claimer} dirty looks. That claim was a lie!")
        if victim.role != "Mafia":
            for voter, target in self.guilty_record:
                if target is victim and voter.alive:
                    self.shift(voter, 0.6)

    # ---------- Day ----------
    def accuse(self, speaker, target, line=None):
        say(f'{speaker}: "{line or f"I think {target} is acting suspicious."}"')
        self.accusations.append((speaker, target))
        self.shift(target, 0.4, speaker)
        if not target.human:
            target.suspicion[speaker] += target.style["grudge"]

    def claim(self, speaker, target, guilty):
        verdict = "MAFIA" if guilty else "innocent"
        say(f'{speaker}: "I\'m the Sheriff! I investigated {target}: they are {verdict}."')
        self.claims.append((speaker, target, guilty))
        self.shift(target, 3 if guilty else -2, speaker)

    def replies(self, accusations_start, claims_start):
        accused = {}  # player -> who accused them this round
        for a, t in self.accusations[accusations_start:]:
            accused.setdefault(t, []).append(a)
        for c, t, guilty in self.claims[claims_start:]:
            if guilty:
                accused.setdefault(t, []).append(c)
        if not accused:
            return

        say("\n--- Replies ---")
        for p, accusers in accused.items():
            accuser = accusers[-1]  # sheriff claims take priority
            claimed = any(c is p for c, _, _ in self.claims)
            if p.human:
                action = choose(f"{accuser} accused you. Your reply:", [
                    "Deny it", "Accuse them back",
                    "Claim Sheriff and call them Mafia", "Stay quiet"])
                if action == "Deny it":
                    say(f'{p}: "That wasn\'t me, I promise."')
                    self.shift(p, -0.4, p)
                elif action == "Accuse them back":
                    self.accuse(p, accuser, f"No, I think it's {accuser}!")
                elif action != "Stay quiet":
                    self.claim(p, accuser, True)
            elif p.role == "Sheriff" and p.checked and not claimed:
                results = [(t, g) for t, g in p.checked.items() if t.alive]
                results.sort(key=lambda r: r[1], reverse=True)  # mafia finds first
                if results:
                    self.claim(p, *results[0])
            elif p.role == "Mafia" and not claimed and any(
                    c is accuser and t is p for c, t, _ in self.claims):
                self.claim(p, accuser, True)  # counter-claim bluff
            elif p.role == "Jester":
                say(f'{p}: "Me? Well... I can\'t really prove it wasn\'t."')
                self.shift(p, 0.5, p)
            elif random.random() < 0.5:
                self.accuse(p, accuser, f"Funny you should say that, {accuser}.")
            else:
                say(f'{p}: "You\'ve got this wrong."')
                self.shift(p, -0.4, p)

    def discuss(self):
        say("\n--- Discussion ---")
        start = len(self.accusations), len(self.claims)
        order = self.alive()
        random.shuffle(order)
        for p in order:
            others = self.alive(p)
            if p.human:
                while self.history and choose("Check the voting history first?", ["No", "Yes"]) == "Yes":
                    print("\n".join(self.history))
                action = choose("Your turn to speak:", [
                    "Accuse someone", "Vouch for someone",
                    "Claim Sheriff (truth or bluff)", "Stay quiet"])
                if action == "Stay quiet":
                    continue
                target = choose("Who?", others)
                if action == "Accuse someone":
                    self.accuse(p, target)
                elif action == "Vouch for someone":
                    say(f'{p}: "I trust {target}."')
                    self.shift(target, -0.7, p)
                else:
                    result = choose("What do you say you found?", ["Mafia", "Innocent"])
                    self.claim(p, target, result == "Mafia")
                continue

            new = [(t, g) for t, g in p.checked.items()
                   if t.alive and (p, t, g) not in self.claims]
            accused_by = [c for c, t, g in self.claims if t is p and g and c.alive]
            guilty = [t for t, g in new if g]
            if guilty:
                self.claim(p, guilty[0], True)
            elif p.role == "Jester" and random.random() < 0.7:
                say(f'{p}: "' + random.choice([
                    "It's not me."]) + '"')
                self.shift(p, 0.7, p)
            elif p.role == "Mafia" and accused_by:
                if not any(c is p for c, _, _ in self.claims):
                    self.claim(p, accused_by[0], True)  # counter-claim bluff
                else:
                    self.accuse(p, accused_by[0], f"{accused_by[0]} is lying about me!")
            elif new and random.random() < 0.25:
                self.claim(p, *new[0])
            elif random.random() < p.style["talk"] * 0.6: #0.6 tones it down a bit
                if p.role == "Mafia":
                    target = random.choice(others)
                else:
                    target = self.top_suspect(p, others)
                self.accuse(p, target, random.choice([
                    f"I've got a bad feeling about {target}.",
                    f"{target} has been too quiet for my liking.",
                    f"My money is on {target}.",
                    f"Can {target} explain themselves?"]))
            else:
                say(f'{p}: "{random.choice(["I am not sure yet.", "Let us not rush this."])}"')
        self.replies(*start)

    def nominate(self):
        say("\n--- Nominations ---")
        voters = self.alive()
        random.shuffle(voters)
        needed = len(voters) // 2 + 1
        say(f"{needed} votes are needed to put someone on trial.")
        tally = {}
        for p in voters:
            others = self.alive(p)
            if p.human:
                pick = choose("Who do you vote to put on trial?", others + ["Skip"])
            else:
                def score(q):
                    return p.suspicion[q] + p.style["follow"] * tally.get(q, 0)
                if p.role == "Mafia":  # go along with the crowd
                    pick = max(others, key=lambda q: tally.get(q, 0) + random.random())
                else:
                    pick = max(others, key=score)
                    if p.checked.get(pick) is None and score(pick) < p.style["nerve"]:
                        pick = "Skip"
            say(f"{p} votes: {pick}")
            self.history.append(f"{p} nominated: {pick}")
            if pick != "Skip":
                tally[pick] = tally.get(pick, 0) + 1
        return next((q for q, n in tally.items() if n >= needed), None)

    def trial(self, accused):
        say(f"\n--- {accused} is on trial ---")
        if accused.human:
            defence = input("Type your defence: ").strip() or "I'm innocent!"
            say(f'{accused}: "{defence}"')
            # The AI can't read free text, so a defence earns a small benefit of the doubt
            self.shift(accused, -0.5)
        elif accused.role == "Sheriff" and accused.checked:
            target, guilty = next(
                ((t, g) for t, g in accused.checked.items() if g and t.alive),
                list(accused.checked.items())[-1])
            self.claim(accused, target, guilty)
            self.shift(accused, -1.5)
        elif accused.role == "Jester":
            say(f'{accused}: "' + random.choice([
                            "You've got the wrong person!",
                            "I'm just a normal townsperson, I swear.",
                            "If you vote me out, the mafia wins.",
                            "Look at who is pushing this vote!"]) + '"')
            self.shift(accused, 0.5)
        else:
            say(f'{accused}: "' + random.choice([
                "You've got the wrong person!",
                "I'm just a normal townsperson, I swear.",
                "If you vote me out, the mafia wins.",
                "Look at who is pushing this vote!"]) + '"')
            self.shift(accused, -random.random())

        guilty_votes = innocent_votes = 0
        for p in self.alive(accused):
            if p.human:
                vote = choose(f"Is {accused} guilty?", ["Guilty", "Innocent"])
            else:
                if p.role == "Mafia":
                    is_guilty = random.random() < 0.75
                elif accused in p.checked:
                    is_guilty = p.checked[accused]
                else:
                    is_guilty = p.suspicion[accused] + random.random() > p.style["doubt"]
                vote = "Guilty" if is_guilty else "Innocent"
            say(f"{p} votes: {vote}")
            self.history.append(f"{p} voted {vote} on {accused}")
            if vote == "Guilty":
                self.guilty_record.append((p, accused))
            guilty_votes += vote == "Guilty"
            innocent_votes += vote == "Innocent"

        say(f"\nGuilty {guilty_votes} - Innocent {innocent_votes}")
        if guilty_votes > innocent_votes:
            self.eliminate(accused, "has been voted out")
            if accused.role == "Jester":
                self.jester_won = True
        else:
            say(f"{accused} is found innocent and stays.")

    def play(self):
        say(f"\nPlayers: {', '.join(map(str, self.players))}")
        say(f"Your role: {self.you.role.upper()}")
        day = 1
        while True:
            self.night()
            if self.winner():
                break
            say(f"\n========== DAY {day} ==========")
            self.history.append(f"--- Day {day} ---")
            say(f"Still alive: {', '.join(map(str, self.alive()))}")
            if self.you.alive:
                say(f"(You are {self.you}, the {self.you.role})")
            self.discuss()
            accused = self.nominate()
            if accused:
                self.trial(accused)
            else:
                say("\nNo majority. Nobody goes on trial today.")
            if self.winner():
                break
            input("\nPress Enter for nightfall...")
            day += 1

        say(f"\n*** {self.winner()} ***")
        for p in self.players:
            say(f"  {p}: {p.role}{'' if p.alive else ' (out)'}")


def main():
    print("===== MAFIA =====")
    name = input("Your name: ").strip() or "You"
    size = choose("How many players (including you)?", [8, 7, 6])
    while True:
        Game(size, name).play()
        if choose("Play again?", ["Yes", "No"]) == "No":
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n")