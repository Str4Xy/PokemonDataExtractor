import ctypes
import os
import threading
import time
import sys
import psutil
import subprocess
import tkinter as tk

from pokemon import Pokemon
from ui import create_ui, update_ui

##### Variables #####
CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.cfg")
PROCESS_NAME = "Playback.exe"
BASE_PARTY_ADRESS = "party_address"
DEBUG_MODE = False

# Constant needed for opening process
PROCESS_ALL_ACCESS = 0x1F0FFF

if ctypes.windll.shell32.IsUserAnAdmin():
    pass
else:
    ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1)
    sys.exit()


# This method reads memory from the current process
def read_memory(process_id, address, size):
    try:
        # Opens process
        kernel32 = ctypes.windll.kernel32
        process_handle = kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, process_id)

        if not process_handle:
            raise Exception("Need admin rights to open process")

        # Convert address into ctypes
        address = ctypes.c_void_p(int(address, 16))

        # Read memory
        buffer = ctypes.create_string_buffer(size)
        bytes_read = ctypes.c_size_t(0)

        if not kernel32.ReadProcessMemory(process_handle, address, buffer, size, ctypes.byref(bytes_read)):
            raise Exception("Couldn't read memory, address may be invalid")

        # Close handle
        kernel32.CloseHandle(process_handle)

        # Returns the read bytes
        return buffer.raw
    except Exception as e:
        print(f"Fehler: {e}")
        return None


# Method to convert binary into int (can handle multiple bytes seperated)
def convert_binary_to_int(binary_value):
    binary_value = binary_value.replace(" ", "")
    return int(binary_value, 2)


# Retrieves the Pokémon's nature from the personality value
def get_pokemon_nature(binary_value):
    decimal = convert_binary_to_int(binary_value)

    # All 25 natures in correct order
    natures = [
        "Hardy", "Lonely", "Brave", "Adamant", "Naughty",
        "Bold", "Docile", "Relaxed", "Impish", "Lax",
        "Timid", "Hasty", "Serious", "Jolly", "Naive",
        "Modest", "Mild", "Quiet", "Bashful", "Rash",
        "Calm", "Gentle", "Sassy", "Careful", "Quirky"
    ]
    # Calculation for nature (p mod 25)
    nature = natures[decimal % len(natures)]
    print(f"Pokémon-Nature: {nature}")
    return nature


# Retrieves the Nickname of the Pokémon
def get_pokemon_nickname(hex_name):
    encoding_table = {
        ### Capital letters
        0xBB: 'A', 0xBC: 'B', 0xBD: 'C', 0xBE: 'D', 0xBF: 'E', 0xC0: 'F', 0xC1: 'G', 0xC2: 'H', 0xC3: 'I',
        0xC4: 'J', 0xC5: 'K', 0xC6: 'L', 0xC7: 'M', 0xC8: 'N', 0xC9: 'O', 0xCA: 'P', 0xCB: 'Q', 0xCC: 'R',
        0xCD: 'S', 0xCE: 'T', 0xCF: 'U', 0xD0: 'V', 0xD1: 'W', 0xD2: 'X', 0xD3: 'Y', 0xD4: 'Z',
        ### letters
        0xD5: 'a', 0xD6: 'b', 0xD7: 'c', 0xD8: 'd', 0xD9: 'e', 0xDA: 'f', 0xDB: 'g', 0xDC: 'h',
        0xDD: 'i', 0xDE: 'j', 0xDF: 'k', 0xE0: 'l', 0xE1: 'm', 0xE2: 'n', 0xE3: 'o', 0xE4: 'p',
        0xE5: 'q', 0xE6: 'r', 0xE7: 's', 0xE8: 't', 0xE9: 'u', 0xEA: 'v', 0xEB: 'w', 0xEC: 'x',
        0xED: 'y', 0xEE: 'z',
        ### numbers
        0xA1: '0', 0xA2: '1', 0xA3: '2', 0xA4: '3', 0xA5: '4',
        0xA6: '5', 0xA7: '6', 0xA8: '7', 0xA9: '8', 0xAA: '9',
        0xFF: ''  # Terminator (if this appears, the name ended)
    }

    # Decodes the nickname
    nickname = ""
    for i in range(0, len(hex_name), 2):  # Process each byte (2 hex characters)
        byte = int(hex_name[i:i + 2], 16)  # Convert hex pair to an integer
        if byte == 0xFF:  # Terminator
            break
        # Adds the appropriate letter, if the byte isn't in the encoding table, will add a "?"
        nickname += encoding_table.get(byte, '?')

    print(f"Pokémon Nickname: {nickname}")
    if DEBUG_MODE:
        print(f"Pokémon Hex Name: {hex_name}")
    return nickname


# Just returns the decimal version of the binary value for the level
def get_pokemon_level(binary_value):
    print(f"Pokémon Level: {convert_binary_to_int(binary_value)}")
    return convert_binary_to_int(binary_value)


# ---------------------------------------- Pokemon's Data --------------------------------------------- #

# Needed for the substructure, the Pokémon Dev's rly were crazy with this shit
substructure_order = [
    "GAEM", "GAME", "GEAM", "GEMA", "GMAE", "GMEA",
    "AGEM", "AGME", "AEGM", "AEMG", "AMGE", "AMEG",
    "EGAM", "EGMA", "EAGM", "EAMG", "EMGA", "EMAG",
    "MGAE", "MGEA", "MAGE", "MAEG", "MEGA", "MEAG"
]


# Extract the Original Trainer ID (OT ID) and return it as a binary string.
def get_ot_id(raw_bytes):
    binary_representation = ''.join(format(byte, '08b') for byte in raw_bytes)
    if DEBUG_MODE:
        print(f"OT ID (Binary): {binary_representation}")
    return binary_representation


# Validate the checksum of the decrypted data.
def validate_checksum(decrypted_data):
    # Sum the 4 unencrypted data substructures and get the 16-bit value
    checksum = sum(decrypted_data) & 0xFFFF  # Only keeps lowest 16 bit, BUT IS THIS CORRECT?

    if DEBUG_MODE:
        print(f"Checksum: {checksum}")

    return checksum


def extract_evs(decrypted_data, ev_offset, pokemon):
    # Extract EVs from the respective bit positions
    pokemon.evs[0] = decrypted_data[ev_offset]  # HP
    pokemon.evs[1] = decrypted_data[ev_offset + 1]  # Attack
    pokemon.evs[2] = decrypted_data[ev_offset + 2]  # Defense
    pokemon.evs[3] = decrypted_data[ev_offset + 3]  # Speed
    pokemon.evs[4] = decrypted_data[ev_offset + 4]  # Special Attack
    pokemon.evs[5] = decrypted_data[ev_offset + 5]  # Special Defense

    # Print the extracted values
    print(f"########## EVs ##########")
    print(f"HP EV: {pokemon.evs[0]}")
    print(f"Attack EV: {pokemon.evs[1]}")
    print(f"Defense EV: {pokemon.evs[2]}")
    print(f"Speed EV: {pokemon.evs[3]}")
    print(f"Special Attack EV: {pokemon.evs[4]}")
    print(f"Special Defense EV: {pokemon.evs[5]}")


def extract_ivs(iv_field, pokemon):
    # Convert the 32-bit field into an integer if it's in byte format
    if isinstance(iv_field, (bytes, bytearray)):
        iv_field = int.from_bytes(iv_field, byteorder='little')
    # Extract IVs from the respective bit positions
    pokemon.ivs[0] = (iv_field >> 0) & 0b11111  # HP
    pokemon.ivs[1] = (iv_field >> 5) & 0b11111  # Attack
    pokemon.ivs[2] = (iv_field >> 10) & 0b11111  # Defense
    pokemon.ivs[3] = (iv_field >> 15) & 0b11111  # Speed
    pokemon.ivs[4] = (iv_field >> 20) & 0b11111  # Special Attack
    pokemon.ivs[5] = (iv_field >> 25) & 0b11111  # Special Defense
    pokemon.is_egg = (iv_field >> 30) & 0b1  # Is Egg
    pokemon.ability = (iv_field >> 31) & 0b1  # Ability

    # Print the extracted values
    print(f"########## IVs ##########")
    print(f"HP IV: {pokemon.ivs[0]}")
    print(f"Attack IV: {pokemon.ivs[1]}")
    print(f"Defense IV: {pokemon.ivs[2]}")
    print(f"Speed IV: {pokemon.ivs[3]}")
    print(f"Special Attack IV: {pokemon.ivs[4]}")
    print(f"Special Defense IV: {pokemon.ivs[5]}")
    print(f"Is Egg: {'Yes' if pokemon.is_egg else 'No'}")
    print(f"Ability: {'Second' if pokemon.ability else 'First'}")


def extract_SpeciesData(decrypted_data, species_offset, pokemon):
    species_data_bytes = decrypted_data[species_offset:species_offset + 2]
    pokemon.species = int.from_bytes(species_data_bytes, byteorder='little')

    print(f"########## Species Data ##########")
    print(f"Species No: {pokemon.species}")


# Decrypt and extract Pokémon EVs and IVs from the encrypted 48-byte data.
def get_pokemon_data(personality_value, ot_id, encrypted_data, pokemon):
    # Compute XOR key (Little Endian version)
    xor_key = convert_binary_to_int(personality_value) ^ convert_binary_to_int(ot_id)
    xor_key_bytes = xor_key.to_bytes(4, byteorder="little")
    if DEBUG_MODE:
        print(f"Decryption XOR Key (Bytes): {xor_key_bytes.hex()}")

    # Decrypt the data, 4 bytes at a time (as described on the website)
    decrypted_data = bytearray()
    for i in range(0, len(encrypted_data), 4):
        chunk = encrypted_data[i:i + 4]
        decrypted_chunk = bytes(b ^ k for b, k in zip(chunk, xor_key_bytes))
        decrypted_data.extend(decrypted_chunk)

    if DEBUG_MODE:
        print(f"Decrypted Data: {decrypted_data.hex()}")

    # Validate checksum (sum of all data substructures in a 16-bit value)
    checksum = validate_checksum(decrypted_data)

    if DEBUG_MODE:
        if checksum != 0:
            print(f"Warning: Invalid checksum ({checksum}), the data may be corrupted.")
        else:
            print("Checksum is valid.")

    # Determine the substructure index based on personality_value modulo 24
    substructure_index = convert_binary_to_int(personality_value) % 24
    if DEBUG_MODE:
        print(f"Substructure index: {substructure_index} ({substructure_order[substructure_index]})")

    # Find the position of "E" in the substructure order to determine where the EVs start
    position_of_e = substructure_order[substructure_index].index("E")
    position_of_m = substructure_order[substructure_index].index("M")
    position_of_g = substructure_order[substructure_index].index("G")

    if DEBUG_MODE:
        print("E " + str(position_of_e))
        print("M " + str(position_of_m))

    # EV offset calculation based on the position of "E"
    ev_offset = position_of_e * 12
    iv_offset = position_of_m * 12 + 4
    species_offset = position_of_g * 12

    # Call the new function to extract EVs
    extract_evs(decrypted_data, ev_offset, pokemon)

    # Extract IVs as before
    iv_data = decrypted_data[iv_offset:iv_offset + 4]
    extract_ivs(iv_data, pokemon)

    extract_SpeciesData(decrypted_data, species_offset, pokemon)


def load_variable_from_file(file_name, variable_name):
    # Konfiguration aus der Datei einlesen und nach der angegebenen Variable suchen
    config = {}

    with open(os.path.join(os.path.dirname(__file__), file_name), 'r') as f:
        for line in f:
            line = line.strip()  # Entferne Leerzeichen und Zeilenumbrüche
            if '=' in line:  # Nur Zeilen mit '=' als Trennzeichen verarbeiten
                key, value = line.split('=', 1)
                config[key.strip()] = value.strip()

    # Gibt den Wert der angegebenen Variable zurück, falls vorhanden
    return config.get(variable_name, None)


def get_process_id_by_name(process_name):
    for proc in psutil.process_iter(['pid', 'name']):
        if proc.info['name'] == process_name:
            return proc.info['pid']
    return None


def start_analyzer_and_wait_for_config():
    # Leere die Konfigurationsdatei, um sicherzustellen, dass sie leer ist
    with open(CONFIG_FILE, 'w') as config_file:
        config_file.write('')

    # Starte die Anwendung
    subprocess.Popen(["Amkira_Pokemon_Analyzer.exe"])

    # Warte auf das Vorhandensein der Datei und dass sie nicht leer ist
    while not os.path.exists(CONFIG_FILE) or os.path.getsize(CONFIG_FILE) == 0:
        time.sleep(0.35)  # Kurze Pause, um zu verhindern, dass der Prozessor überlastet wird

    return True


def read_pokemon_from_memory(current_address, pokemon):
    personality_value = None
    ot_id = None

    address_for_now = current_address

    for offset, size, handler in offsets_and_sizes:
        address_to_read = hex(int(address_for_now, 16) + offset)[2:].upper()
        value = read_memory(process_id, address_to_read, size)

        if value:
            original_binary = ''.join(format(byte, '08b') for byte in value)
            hex_representation = ''.join(format(byte, '02X') for byte in value)
            big_endian_binary = ''.join(format(byte, '08b') for byte in reversed(value))
            big_endian_hex = ''.join(format(byte, '02X') for byte in reversed(value))

            if DEBUG_MODE:
                print(f"Wert an Adresse {address_to_read} (Binär, Little Endian): {original_binary}")
                print(f"Wert an Adresse {address_to_read} (Hexadezimal): {hex_representation}")
                print(f"Wert an Adresse {address_to_read} (Binär, Big Endian): {big_endian_binary}")
                print(f"Wert an Adresse {address_to_read} (Hexadezimal, Big Endian): {big_endian_hex}")

            if handler == get_pokemon_nature:
                personality_value = big_endian_binary
                pokemon.nature = handler(big_endian_binary)
            if handler == get_pokemon_nickname:
                pokemon.name = handler(hex_representation)
            elif handler == get_ot_id:
                ot_id = big_endian_binary
            elif handler == get_pokemon_data:
                if personality_value and ot_id:
                    handler(personality_value, ot_id, value)
                else:
                    print("Error: Personality Value and OT ID must be set before decrypting data.")
            elif handler == get_pokemon_level:
                pokemon.level = handler(original_binary)
        else:
            print(f"Fehler beim Lesen der Adresse {current_address}")

        print("---------------------")


#######################################################     UI PART     #######################################################
def ui_thread(pokemon_party):
    window = tk.Tk()
    frames = create_ui(window)

    def refresh_ui():
        while True:
            update_ui(pokemon_party, frames)
            window.update_idletasks()
            window.update()

    threading.Thread(target=refresh_ui, daemon=True).start()
    window.mainloop()


###############################################################################################################################

if __name__ == "__main__":
    process_id = get_process_id_by_name(PROCESS_NAME)
    base_address = load_variable_from_file(CONFIG_FILE, BASE_PARTY_ADRESS)

    if not start_analyzer_and_wait_for_config():
        print("Fehler: Die Konfigurationsdatei konnte nicht gefunden oder geschrieben werden.")
        os.system("pause")

    if process_id is None:
        print(f"Fehler: Prozess '{PROCESS_NAME}' konnte nicht gefunden werden.")
        os.system("pause")

    if base_address is None:
        print("Fehler: party_address konnte nicht aus der Datei geladen werden.")
        os.system("pause")

    offsets_and_sizes = [
        (0x00, 4, get_pokemon_nature),  # Personality Value (4 bytes)
        (0x04, 4, get_ot_id),  # OT ID (4 bytes)
        (0x08, 10, get_pokemon_nickname),  # Nickname (10 bytes)
        (0x20, 48, get_pokemon_data),  # Data (48 bytes)
        (0x54, 1, get_pokemon_level),  # Level (1 byte)
    ]

    # Starts UI Stuff
    pokemon_party = [Pokemon() for _ in range(7)]
    threading.Thread(target=ui_thread, args=(pokemon_party,), daemon=True).start()

    while True:
        counter = 0
        current_address = base_address

        while counter < 7:
            read_pokemon_from_memory(current_address, pokemon_party[counter])
            counter += 1

            byte_shift = 100 * (counter + 1)
            current_address = hex(int(current_address, 16) + 100)[2:].upper()

        os.system("pause")
        time.sleep(0.35)
