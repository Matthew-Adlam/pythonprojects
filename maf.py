#!/usr/bin/env python3
"""Terminal Mafia: you vs computer players. Run with: python mafia.py"""
import random
import time

NAMES = ["Alex", "Bella", "Chen", "Dev", "Ella", "Finn", "Grace", "Hemi"]
DELAY = 0.6  # seconds between messages (set to 0 for instant)


def say(text=""):
    print(text)
    time.sleep(DELAY)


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


class Player:
    def __init__(self, name, role, human=False):
        self.name, self.role, self.human = name, role, human
        self.alive = True
        self.suspicion = {}    # how much this AI suspects each other player
        self.checked = {}      # sheriff only: player -> is mafia
        self.last_saved = None  # doctor only

    def __str__(self):
        return self.name


class Game:
    def __init__(self, size, your_name):
        roles = ["Mafia", "Doctor", "Sheriff"] + ["Civilian"] * (size - 3)
        random.shuffle(roles)
        names = random.sample([n for n in NAMES if n.lower() != your_name.lower()], size - 1)
        self.players = [Player(your_name, roles[0], True)]
        self.players += [Player(n, r) for n, r in zip(names, roles[1:])]
        random.shuffle(self.players)
        self.you = next(p for p in self.players if p.human)
        for p in self.players:
            p.suspicion = {q: random.random() for q in self.players if q is not p}
        self.claims = []  # (claimer, target, is_mafia) public sheriff claims
        self.accusations = []  # (accuser, target)

    def alive(self, exclude=None):
        return [p for p in self.players if p.alive and p is not exclude]

    def winner(self):
        mafia = sum(p.role == "Mafia" for p in self.alive())
        if mafia == 0:
            return "The TOWN wins!"
        if mafia >= len(self.alive()) - mafia:
            return "The MAFIA wins!"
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
        return [c for c, _, _ in self.claims if c.alive]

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
                        kill = random.choice(others + accusers)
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

    # ---------- Day ----------
    def accuse(self, speaker, target, line=None):
        say(f'{speaker}: "{line or f"I think {target} is acting suspicious."}"')
        self.accusations.append((speaker, target))
        self.shift(target, 0.7, speaker)
        if not target.human:
            target.suspicion[speaker] += 1

    def claim(self, speaker, target, guilty):
        verdict = "MAFIA" if guilty else "innocent"
        say(f'{speaker}: "I\'m the Sheriff! I investigated {target}: they are {verdict}."')
        self.claims.append((speaker, target, guilty))
        self.shift(target, 3 if guilty else -2, speaker)

    def discuss(self):
        say("\n--- Discussion ---")
        order = self.alive()
        random.shuffle(order)
        for p in order:
            others = self.alive(p)
            if p.human:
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
            elif p.role == "Mafia" and accused_by:
                if not any(c is p for c, _, _ in self.claims):
                    self.claim(p, accused_by[0], True)  # counter-claim bluff
                else:
                    self.accuse(p, accused_by[0], f"{accused_by[0]} is lying about me!")
            elif new and random.random() < 0.25:
                self.claim(p, *new[0])
            elif random.random() < 0.7:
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
                    return p.suspicion[q] + 0.6 * tally.get(q, 0)
                if p.role == "Mafia":  # go along with the crowd
                    pick = max(others, key=lambda q: tally.get(q, 0) + random.random())
                else:
                    pick = max(others, key=score)
                    if p.checked.get(pick) is None and score(pick) < 0.9:
                        pick = "Skip"
            say(f"{p} votes: {pick}")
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
                    is_guilty = p.suspicion[accused] + random.random() > 1.8
                vote = "Guilty" if is_guilty else "Innocent"
            say(f"{p} votes: {vote}")
            guilty_votes += vote == "Guilty"
            innocent_votes += vote == "Innocent"

        say(f"\nGuilty {guilty_votes} - Innocent {innocent_votes}")
        if guilty_votes > innocent_votes:
            self.eliminate(accused, "has been voted out")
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
    size = choose("How many players (including you)?", [6, 5, 4])
    while True:
        Game(size, name).play()
        if choose("Play again?", ["Yes", "No"]) == "No":
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")