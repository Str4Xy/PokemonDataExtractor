class Pokemon:
    def __init__(self, name=None, level=None, nature=None, evs=None, ivs=None, species=None, is_egg=False, ability=None):
        self.name = name
        self.level = level
        self.nature = nature
        self.evs = evs or [0, 0, 0, 0, 0, 0]
        self.ivs = ivs or [0, 0, 0, 0, 0, 0]
        self.species = species
        self.is_egg = is_egg
        self.ability = ability

    def __str__(self):
        return (f"Name: {self.name}\n"
                f"Level: {self.level}\n"
                f"Nature: {self.nature}\n"
                f"Species: {self.species if self.species else 'Unknown'}\n"
                f"Is Egg: {'Yes' if self.is_egg else 'No'}\n"
                f"Ability: {'Second' if self.ability else 'First'}\n"
                f"EVs: {self.evs}\n"
                f"IVs: {self.ivs}")
