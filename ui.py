import tkinter as tk
from tkinter import PhotoImage

def create_ui(window):
    window.title("Pokemon Analyzer")
    window.geometry("1400x645")
    window.resizable(False, False)

    frames = []
    stats = ["HP", "Attack", "Defense", "Sp. Atk", "Sp. Def", "Speed"]

    for idx in range(7):
        frame = tk.Frame(window, bg="#808080", highlightbackground="#ccd1d1", highlightthickness=1, bd=3, relief="ridge")
        frame.grid(row=0, column=idx, padx=5, pady=5, sticky="n")

        # Placeholder for image
        pokemon_image = PhotoImage(file="img/pokemon/placeholder.png")
        pokemon_image_label = tk.Label(frame, image=pokemon_image, bg="gray")
        pokemon_image_label.image = pokemon_image  # Keep reference
        pokemon_image_label.grid(row=0, column=0, columnspan=3, padx=15, pady=5, sticky="n")

        # Name and level label
        name_level_label = tk.Label(frame, text="", bg="gray")
        name_level_label.grid(row=1, column=0, columnspan=3, padx=5, pady=5, sticky="n")

        # Nature label
        nature_label = tk.Label(frame, text="", bg="gray")
        nature_label.grid(row=2, column=0, padx=5, pady=2, sticky="w")

        # EV/IV labels
        ev_labels = []
        iv_labels = []
        for i, stat in enumerate(stats):
            stat_label = tk.Label(frame, text=f"{stat}: ", bg="gray", fg="white", relief="solid", borderwidth=1, font=("Arial", 10, "bold"), width=8, anchor="w")
            ev_value_label = tk.Label(frame, text="", bg="gray", fg="white", relief="solid", borderwidth=1, width=4)
            iv_value_label = tk.Label(frame, text="", bg="gray", fg="white", relief="solid", borderwidth=1, width=3)

            stat_label.grid(row=3 + i, column=0, padx=5, pady=2, sticky="w")
            ev_value_label.grid(row=3 + i, column=1, padx=5, pady=2, sticky="w")
            iv_value_label.grid(row=3 + i, column=2, padx=5, pady=2, sticky="w")

            ev_labels.append(ev_value_label)
            iv_labels.append(iv_value_label)

        frames.append({"frame": frame, "name_level": name_level_label, "nature": nature_label, "evs": ev_labels, "ivs": iv_labels})

    return frames

def update_ui(pokemon_party, frames):
    for idx, pokemon in enumerate(pokemon_party):
        frame = frames[idx]

        # Update name and level
        name_level_label = frame["name_level"]
        name_level_label["text"] = f"{pokemon.name} - Level: {pokemon.level}"

         # Update nature
        nature_label = frame["nature"]
        nature_label["text"] = pokemon.nature

        # Update EVs and IVs
        for i in range(6):
            frame["evs"][i]["text"] = pokemon.evs[i]
            frame["ivs"][i]["text"] = pokemon.ivs[i]