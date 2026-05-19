import requests
import openpyxl
import time
import random
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter.ttk import Combobox, Progressbar, LabelFrame
import threading
import json
import os
from datetime import datetime
from bs4 import BeautifulSoup
import re

# ============================================================
# API KEY'LER (İsterseniz doldurun)
# ============================================================
STEAM_API_KEY = ""  # https://steamcommunity.com/dev/apikey
CSFLOAT_API_KEY = ""  # https://csfloat.com/profile/api

# ============================================================
# DOSYA AYARLARI
# ============================================================
HISTORY_FILE = "islem_gecmisi.json"
LOG_FILE = "arbitraj_log.txt"
CONFIG_FILE = "arbitraj_config.json"

def write_log(text):
    timestamp = datetime.now().strftime("%H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"{timestamp} - {text}\n")
    print(f"{timestamp} - {text}")

# ============================================================
# İŞLEM GEÇMİŞİ SINIFI
# ============================================================
class HistoryManager:
    def __init__(self):
        self.history = self.load()
    
    def load(self):
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"islemler": [], "toplam_kar": 0, "toplam_islem": 0}
    
    def save(self):
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(self.history, f, indent=2, ensure_ascii=False)
    
    def add(self, mode, category, item_count, profit_count, duration, method):
        islem = {
            "tarih": datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
            "mod": "Steam'de SAT" if mode == "steam_sell" else "CSFloat'ta SAT",
            "kategori": category,
            "urun_sayisi": item_count,
            "karli_urun": profit_count,
            "sure_dakika": round(duration / 60, 1),
            "yontem": method
        }
        self.history["islemler"].insert(0, islem)
        self.history["toplam_islem"] += 1
        self.history["toplam_kar"] += profit_count
        
        # Son 50 işlemi tut
        if len(self.history["islemler"]) > 50:
            self.history["islemler"] = self.history["islemler"][:50]
        
        self.save()
    
    def get_last_operations(self, count=10):
        return self.history["islemler"][:count]
    
    def get_stats(self):
        return {
            "toplam_islem": self.history["toplam_islem"],
            "toplam_karli": self.history["toplam_kar"],
            "son_islem": self.history["islemler"][0] if self.history["islemler"] else None
        }

# ============================================================
# TÜM KATEGORİLER - 10$ ALTI - EKSİKSİZ LİSTE
# ============================================================

ALL_ITEMS = {
    "📦 KASALAR": [
        "Operation Breakout Case", "Chroma 3 Case", "Gamma 2 Case",
        "Glove Case", "Spectrum Case", "Spectrum 2 Case",
        "Horizon Case", "Danger Zone Case", "Prisma Case",
        "Prisma 2 Case", "CS20 Case", "Fracture Case",
        "Snakebite Case", "Dreams & Nightmares Case", "Recoil Case",
        "Revolution Case", "Kilowatt Case", "Clutch Case",
        "Operation Phoenix Case", "Winter Offensive Case",
        "Huntsman Case", "Falchion Case", "Shadow Case",
        "Revolver Case", "Operation Wildfire Case", "Operation Hydra Case",
        "Chroma 2 Case", "Gamma Case", "Chroma Case",
        "Operation Vanguard Case", "eSports 2013 Case",
        "eSports 2013 Winter Case", "eSports 2014 Summer Case",
        "Operation Breakout Case", "CS:GO Weapon Case",
        "CS:GO Weapon Case 2", "CS:GO Weapon Case 3",
        "Community Sticker Capsule 1", "Community Graffiti Box",
    ],

    "🎯 TÜFEKLER": [
        # AK-47
        "AK-47 | Redline (Field-Tested)", "AK-47 | Redline (Battle-Scarred)",
        "AK-47 | Elite Build (Field-Tested)", "AK-47 | Elite Build (Minimal Wear)",
        "AK-47 | Blue Laminate (Field-Tested)", "AK-47 | Blue Laminate (Minimal Wear)",
        "AK-47 | Predator (Field-Tested)", "AK-47 | Predator (Minimal Wear)",
        "AK-47 | Uncharted (Field-Tested)", "AK-47 | Uncharted (Minimal Wear)",
        "AK-47 | Cartel (Field-Tested)", "AK-47 | Cartel (Minimal Wear)",
        "AK-47 | Orbit Mk01 (Field-Tested)", "AK-47 | Orbit Mk01 (Minimal Wear)",
        "AK-47 | Emerald Pinstripe (Field-Tested)", "AK-47 | Emerald Pinstripe (Minimal Wear)",
        "AK-47 | Slate (Field-Tested)", "AK-47 | Slate (Minimal Wear)",
        "AK-47 | Rat Rod (Field-Tested)", "AK-47 | Rat Rod (Minimal Wear)",
        "AK-47 | Jungle Spray (Field-Tested)", "AK-47 | Safari Mesh (Field-Tested)",
        "AK-47 | Ice Coaled (Field-Tested)", "AK-47 | Legion of Anubis (Field-Tested)",
        "AK-47 | Phantom Disruptor (Field-Tested)", "AK-47 | Baroque Purple (Field-Tested)",
        
        # M4A4
        "M4A4 | Asiimov (Field-Tested)", "M4A4 | Asiimov (Battle-Scarred)",
        "M4A4 | Griffin (Field-Tested)", "M4A4 | Griffin (Minimal Wear)",
        "M4A4 | Evil Daimyo (Field-Tested)", "M4A4 | Evil Daimyo (Minimal Wear)",
        "M4A4 | Magnesium (Field-Tested)", "M4A4 | Magnesium (Minimal Wear)",
        "M4A4 | Faded Zebra (Field-Tested)", "M4A4 | Faded Zebra (Minimal Wear)",
        "M4A4 | Mainframe (Field-Tested)", "M4A4 | Mainframe (Minimal Wear)",
        "M4A4 | Poly Mag (Field-Tested)", "M4A4 | Cyber Security (Field-Tested)",
        "M4A4 | Tooth Fairy (Field-Tested)", "M4A4 | Converter (Field-Tested)",
        "M4A4 | Red DDPAT (Field-Tested)", "M4A4 | Tornado (Field-Tested)",
        "M4A4 | Global Offensive (Field-Tested)", "M4A4 | Desolate Space (Battle-Scarred)",
        "M4A4 | The Emperor (Battle-Scarred)", "M4A4 | Buzz Kill (Battle-Scarred)",
        "M4A4 | Dragon King (Field-Tested)", "M4A4 | Bullet Rain (Field-Tested)",
        "M4A4 | Desert-Strike (Field-Tested)", "M4A4 | Modern Hunter (Field-Tested)",
        
        # M4A1-S
        "M4A1-S | Hyper Beast (Field-Tested)", "M4A1-S | Hyper Beast (Battle-Scarred)",
        "M4A1-S | Flashback (Field-Tested)", "M4A1-S | Flashback (Minimal Wear)",
        "M4A1-S | Nightmare (Field-Tested)", "M4A1-S | Nightmare (Minimal Wear)",
        "M4A1-S | Briefing (Field-Tested)", "M4A1-S | Briefing (Minimal Wear)",
        "M4A1-S | VariCamo (Field-Tested)", "M4A1-S | Basilisk (Field-Tested)",
        "M4A1-S | Nitro (Field-Tested)", "M4A1-S | Nitro (Minimal Wear)",
        "M4A1-S | Guardian (Field-Tested)", "M4A1-S | Guardian (Minimal Wear)",
        "M4A1-S | Player Two (Field-Tested)", "M4A1-S | Player Two (Minimal Wear)",
        "M4A1-S | Blood Tiger (Field-Tested)", "M4A1-S | Dark Water (Field-Tested)",
        "M4A1-S | Atomic Alloy (Field-Tested)", "M4A1-S | Cyrex (Field-Tested)",
        "M4A1-S | Mecha Industries (Battle-Scarred)", "M4A1-S | Decimator (Battle-Scarred)",
        "M4A1-S | Chantico's Fire (Battle-Scarred)", "M4A1-S | Golden Coil (Battle-Scarred)",
        
        # AWP
        "AWP | Electric Hive (Field-Tested)", "AWP | Electric Hive (Minimal Wear)",
        "AWP | Worm God (Field-Tested)", "AWP | Worm God (Minimal Wear)",
        "AWP | Phobos (Field-Tested)", "AWP | Phobos (Minimal Wear)",
        "AWP | Sun in Leo (Field-Tested)", "AWP | Sun in Leo (Minimal Wear)",
        "AWP | Elite Build (Field-Tested)", "AWP | Elite Build (Minimal Wear)",
        "AWP | Atheris (Field-Tested)", "AWP | Atheris (Minimal Wear)",
        "AWP | Acheron (Field-Tested)", "AWP | Acheron (Minimal Wear)",
        "AWP | Pit Viper (Field-Tested)", "AWP | Safari Mesh (Field-Tested)",
        "AWP | Mortis (Field-Tested)", "AWP | Mortis (Minimal Wear)",
        "AWP | Exoskeleton (Field-Tested)", "AWP | Exoskeleton (Minimal Wear)",
        "AWP | Duality (Field-Tested)", "AWP | Capillary (Field-Tested)",
        "AWP | Redline (Battle-Scarred)", "AWP | Fever Dream (Battle-Scarred)",
        "AWP | Man-o'-war (Battle-Scarred)", "AWP | BOOM (Battle-Scarred)",
        "AWP | Corticera (Field-Tested)", "AWP | Black Nile (Field-Tested)",
        "AWP | Chromatic Aberration (Field-Tested)", "AWP | Asiimov (Battle-Scarred)",
        
        # FAMAS
        "FAMAS | Mecha Industries (Field-Tested)", "FAMAS | Mecha Industries (Minimal Wear)",
        "FAMAS | Roll Cage (Field-Tested)", "FAMAS | Roll Cage (Minimal Wear)",
        "FAMAS | Neural Net (Field-Tested)", "FAMAS | Neural Net (Minimal Wear)",
        "FAMAS | Afterimage (Field-Tested)", "FAMAS | Afterimage (Minimal Wear)",
        "FAMAS | Pulse (Field-Tested)", "FAMAS | Valence (Field-Tested)",
        "FAMAS | Commemoration (Field-Tested)", "FAMAS | ZX Spectron (Field-Tested)",
        "FAMAS | Styx (Field-Tested)", "FAMAS | Teardown (Field-Tested)",
        "FAMAS | Crypsis (Field-Tested)", "FAMAS | Decommissioned (Field-Tested)",
        "FAMAS | Eye of Athena (Field-Tested)", "FAMAS | Dark Water (Field-Tested)",
        "FAMAS | Colony (Field-Tested)", "FAMAS | Contrast Spray (Field-Tested)",
        
        # Galil AR
        "Galil AR | Sugar Rush (Field-Tested)", "Galil AR | Sugar Rush (Minimal Wear)",
        "Galil AR | Rocket Pop (Field-Tested)", "Galil AR | Rocket Pop (Minimal Wear)",
        "Galil AR | Eco (Field-Tested)", "Galil AR | Eco (Minimal Wear)",
        "Galil AR | Cerberus (Field-Tested)", "Galil AR | Cerberus (Minimal Wear)",
        "Galil AR | Tuxedo (Field-Tested)", "Galil AR | Stone Cold (Field-Tested)",
        "Galil AR | Orange DDPAT (Field-Tested)", "Galil AR | Sage Spray (Field-Tested)",
        "Galil AR | Chatterbox (Battle-Scarred)", "Galil AR | Sandstorm (Field-Tested)",
        "Galil AR | Tornado (Field-Tested)", "Galil AR | Urban Rubble (Field-Tested)",
        "Galil AR | Firefight (Field-Tested)", "Galil AR | Winter Forest (Field-Tested)",
        "Galil AR | Akoben (Field-Tested)", "Galil AR | Connexion (Field-Tested)",
        
        # SG 553
        "SG 553 | Ultraviolet (Field-Tested)", "SG 553 | Ultraviolet (Minimal Wear)",
        "SG 553 | Pulse (Field-Tested)", "SG 553 | Pulse (Minimal Wear)",
        "SG 553 | Cyrex (Field-Tested)", "SG 553 | Cyrex (Minimal Wear)",
        "SG 553 | Tiger Moth (Field-Tested)", "SG 553 | Tiger Moth (Minimal Wear)",
        "SG 553 | Aloha (Field-Tested)", "SG 553 | Bulldozer (Field-Tested)",
        "SG 553 | Wave Spray (Field-Tested)", "SG 553 | Atlas (Field-Tested)",
        "SG 553 | Army Sheen (Field-Tested)", "SG 553 | Damascus Steel (Field-Tested)",
        "SG 553 | Triarch (Field-Tested)", "SG 553 | Fallout Warning (Field-Tested)",
        "SG 553 | Heavy Metal (Field-Tested)", "SG 553 | Anodized Navy (Field-Tested)",
        "SG 553 | Integrale (Battle-Scarred)", "SG 553 | Darkwing (Field-Tested)",
        
        # AUG
        "AUG | Chameleon (Field-Tested)", "AUG | Chameleon (Minimal Wear)",
        "AUG | Wings (Field-Tested)", "AUG | Wings (Minimal Wear)",
        "AUG | Ricochet (Field-Tested)", "AUG | Ricochet (Minimal Wear)",
        "AUG | Fleet Flock (Field-Tested)", "AUG | Midnight Lily (Field-Tested)",
        "AUG | Syd Mead (Field-Tested)", "AUG | Random Access (Field-Tested)",
        "AUG | Surveillance (Field-Tested)", "AUG | Triqua (Field-Tested)",
        "AUG | Storm (Field-Tested)", "AUG | Hot Rod (Field-Tested)",
        "AUG | Colony (Field-Tested)", "AUG | Contractor (Field-Tested)",
        "AUG | Navy Murano (Field-Tested)", "AUG | Carved Jade (Field-Tested)",
        "AUG | Momentum (Field-Tested)", "AUG | Plague (Field-Tested)",
        
        # SSG 08
        "SSG 08 | Abyss (Field-Tested)", "SSG 08 | Abyss (Minimal Wear)",
        "SSG 08 | Necropos (Field-Tested)", "SSG 08 | Necropos (Minimal Wear)",
        "SSG 08 | Dragonfire (Field-Tested)", "SSG 08 | Dragonfire (Minimal Wear)",
        "SSG 08 | Bloodshot (Field-Tested)", "SSG 08 | Bloodshot (Minimal Wear)",
        "SSG 08 | Acid Fade (Field-Tested)", "SSG 08 | Red Stone (Field-Tested)",
        "SSG 08 | Turbo Peek (Field-Tested)", "SSG 08 | Spring Twilly (Field-Tested)",
        "SSG 08 | Death's Head (Field-Tested)", "SSG 08 | Sand Dune (Field-Tested)",
        "SSG 08 | Blue Spruce (Field-Tested)", "SSG 08 | Dark Water (Field-Tested)",
        "SSG 08 | Threat Detected (Field-Tested)", "SSG 08 | Mainframe (Field-Tested)",
        "SSG 08 | Blood in the Water (Battle-Scarred)", "SSG 08 | Big Iron (Battle-Scarred)",
        
        # SCAR-20
        "SCAR-20 | Cyrex (Field-Tested)", "SCAR-20 | Cyrex (Minimal Wear)",
        "SCAR-20 | Cardiac (Field-Tested)", "SCAR-20 | Outbreak (Field-Tested)",
        "SCAR-20 | Bloodsport (Battle-Scarred)", "SCAR-20 | Green Marine (Field-Tested)",
        "SCAR-20 | Army Sheen (Field-Tested)", "SCAR-20 | Contractor (Field-Tested)",
        "SCAR-20 | Sand Mesh (Field-Tested)", "SCAR-20 | Storm (Field-Tested)",
        
        # G3SG1
        "G3SG1 | Chronos (Field-Tested)", "G3SG1 | Chronos (Minimal Wear)",
        "G3SG1 | Stinger (Field-Tested)", "G3SG1 | Violet Murano (Field-Tested)",
        "G3SG1 | Flux (Field-Tested)", "G3SG1 | Orange Crash (Field-Tested)",
        "G3SG1 | Desert Storm (Field-Tested)", "G3SG1 | Safari Mesh (Field-Tested)",
        "G3SG1 | Jungle Dashed (Field-Tested)", "G3SG1 | Polar Camo (Field-Tested)",
    ],

    "🔫 TABANCALAR": [
        # Desert Eagle
        "Desert Eagle | Conspiracy (Field-Tested)", "Desert Eagle | Conspiracy (Minimal Wear)",
        "Desert Eagle | Bronze Deco (Field-Tested)", "Desert Eagle | Bronze Deco (Minimal Wear)",
        "Desert Eagle | Corinthian (Field-Tested)", "Desert Eagle | Corinthian (Minimal Wear)",
        "Desert Eagle | Naga (Field-Tested)", "Desert Eagle | Naga (Minimal Wear)",
        "Desert Eagle | Directive (Field-Tested)", "Desert Eagle | Directive (Minimal Wear)",
        "Desert Eagle | Midnight Storm (Field-Tested)", "Desert Eagle | Trigger Discipline (Field-Tested)",
        "Desert Eagle | Heirloom (Field-Tested)", "Desert Eagle | Mecha Industries (Field-Tested)",
        "Desert Eagle | Light Rail (Field-Tested)", "Desert Eagle | Oxide Blaze (Field-Tested)",
        "Desert Eagle | Tilted (Field-Tested)", "Desert Eagle | Night (Field-Tested)",
        "Desert Eagle | Urban DDPAT (Field-Tested)", "Desert Eagle | Mudder (Field-Tested)",
        "Desert Eagle | Blue Ply (Field-Tested)", "Desert Eagle | Meteorite (Field-Tested)",
        "Desert Eagle | Crimson Web (Field-Tested)", "Desert Eagle | Golden Koi (Field-Tested)",
        "Desert Eagle | Cobalt Disruption (Field-Tested)", "Desert Eagle | Hypnotic (Field-Tested)",
        "Desert Eagle | Code Red (Battle-Scarred)", "Desert Eagle | Kumicho Dragon (Battle-Scarred)",
        "Desert Eagle | Pilot (Field-Tested)", "Desert Eagle | Sputnik (Field-Tested)",
        
        # USP-S
        "USP-S | Cortex (Field-Tested)", "USP-S | Cortex (Minimal Wear)",
        "USP-S | Flashback (Field-Tested)", "USP-S | Flashback (Minimal Wear)",
        "USP-S | Blueprint (Field-Tested)", "USP-S | Blueprint (Minimal Wear)",
        "USP-S | Cyrex (Field-Tested)", "USP-S | Cyrex (Minimal Wear)",
        "USP-S | Torque (Field-Tested)", "USP-S | Torque (Minimal Wear)",
        "USP-S | Serum (Field-Tested)", "USP-S | Serum (Minimal Wear)",
        "USP-S | Guardian (Factory New)", "USP-S | Guardian (Minimal Wear)",
        "USP-S | Stainless (Factory New)", "USP-S | Stainless (Minimal Wear)",
        "USP-S | Overgrowth (Field-Tested)", "USP-S | Overgrowth (Minimal Wear)",
        "USP-S | Ticket to Hell (Field-Tested)", "USP-S | Monster Mashup (Field-Tested)",
        "USP-S | Black Lotus (Field-Tested)", "USP-S | Target Acquired (Field-Tested)",
        "USP-S | Royal Blue (Field-Tested)", "USP-S | Lead Conduit (Field-Tested)",
        "USP-S | Blood Tiger (Field-Tested)", "USP-S | Forest Leaves (Field-Tested)",
        "USP-S | Para Green (Field-Tested)", "USP-S | Check Engine (Field-Tested)",
        "USP-S | Purple DDPAT (Field-Tested)", "USP-S | Pathfinder (Field-Tested)",
        "USP-S | Ancient Visions (Field-Tested)", "USP-S | Brain Dead (Field-Tested)",
        "USP-S | Orion (Battle-Scarred)", "USP-S | Kill Confirmed (Battle-Scarred)",
        "USP-S | Neo-Noir (Battle-Scarred)", "USP-S | Whiteout (Field-Tested)",
        
        # Glock-18
        "Glock-18 | Water Elemental (Field-Tested)", "Glock-18 | Water Elemental (Minimal Wear)",
        "Glock-18 | Moonrise (Field-Tested)", "Glock-18 | Moonrise (Minimal Wear)",
        "Glock-18 | Vogue (Field-Tested)", "Glock-18 | Vogue (Minimal Wear)",
        "Glock-18 | Bunsen Burner (Field-Tested)", "Glock-18 | Bunsen Burner (Minimal Wear)",
        "Glock-18 | Ironwork (Field-Tested)", "Glock-18 | Ironwork (Minimal Wear)",
        "Glock-18 | Wasteland Rebel (Field-Tested)", "Glock-18 | Wasteland Rebel (Minimal Wear)",
        "Glock-18 | Grinder (Factory New)", "Glock-18 | Grinder (Minimal Wear)",
        "Glock-18 | Candy Apple (Factory New)", "Glock-18 | Candy Apple (Minimal Wear)",
        "Glock-18 | Sacrifice (Field-Tested)", "Glock-18 | Oxide Blaze (Field-Tested)",
        "Glock-18 | Bullet Queen (Field-Tested)", "Glock-18 | Umbral Rabbit (Field-Tested)",
        "Glock-18 | Dragon Tattoo (Field-Tested)", "Glock-18 | Catacombs (Field-Tested)",
        "Glock-18 | Blue Fissure (Field-Tested)", "Glock-18 | Death Rattle (Field-Tested)",
        "Glock-18 | Clear Polymer (Field-Tested)", "Glock-18 | High Beam (Field-Tested)",
        "Glock-18 | Weasel (Field-Tested)", "Glock-18 | Steel Disruption (Field-Tested)",
        "Glock-18 | Warhawk (Field-Tested)", "Glock-18 | Off World (Field-Tested)",
        "Glock-18 | Franklin (Field-Tested)", "Glock-18 | Red Tire (Field-Tested)",
        "Glock-18 | Nuclear Garden (Field-Tested)", "Glock-18 | Pink DDPAT (Battle-Scarred)",
        
        # P250
        "P250 | Asiimov (Field-Tested)", "P250 | Asiimov (Minimal Wear)",
        "P250 | Muertos (Field-Tested)", "P250 | Muertos (Minimal Wear)",
        "P250 | See Ya Later (Field-Tested)", "P250 | See Ya Later (Minimal Wear)",
        "P250 | Cartel (Factory New)", "P250 | Cartel (Minimal Wear)",
        "P250 | Splash (Field-Tested)", "P250 | Splash (Minimal Wear)",
        "P250 | Mehndi (Field-Tested)", "P250 | Mehndi (Minimal Wear)",
        "P250 | Undertow (Field-Tested)", "P250 | Undertow (Minimal Wear)",
        "P250 | Supernova (Field-Tested)", "P250 | Supernova (Minimal Wear)",
        "P250 | Franklin (Field-Tested)", "P250 | Valence (Field-Tested)",
        "P250 | Cyber Shell (Field-Tested)", "P250 | Digital Architect (Field-Tested)",
        "P250 | Metallic DDPAT (Field-Tested)", "P250 | Hive (Field-Tested)",
        "P250 | Mint Kimono (Field-Tested)", "P250 | Drought (Field-Tested)",
        "P250 | Sand Dune (Field-Tested)", "P250 | Bone Mask (Field-Tested)",
        "P250 | Gunsmoke (Field-Tested)", "P250 | Steel Disruption (Field-Tested)",
        "P250 | Whiteout (Field-Tested)", "P250 | Crimson Kimono (Field-Tested)",
        
        # Five-SeveN
        "Five-SeveN | Case Hardened (Field-Tested)", "Five-SeveN | Case Hardened (Minimal Wear)",
        "Five-SeveN | Monkey Business (Field-Tested)", "Five-SeveN | Monkey Business (Minimal Wear)",
        "Five-SeveN | Retrobution (Field-Tested)", "Five-SeveN | Retrobution (Minimal Wear)",
        "Five-SeveN | Fowl Play (Field-Tested)", "Five-SeveN | Fowl Play (Minimal Wear)",
        "Five-SeveN | Triumvirate (Field-Tested)", "Five-SeveN | Urban Hazard (Field-Tested)",
        "Five-SeveN | Copper Galaxy (Field-Tested)", "Five-SeveN | Kami (Field-Tested)",
        "Five-SeveN | Forest Night (Field-Tested)", "Five-SeveN | Withered Vine (Field-Tested)",
        "Five-SeveN | Orange Peel (Field-Tested)", "Five-SeveN | Candy Apple (Field-Tested)",
        "Five-SeveN | Hot Shot (Field-Tested)", "Five-SeveN | Coolant (Field-Tested)",
        "Five-SeveN | Nightshade (Field-Tested)", "Five-SeveN | Contractor (Field-Tested)",
        "Five-SeveN | Jungle (Field-Tested)", "Five-SeveN | Silver Quartz (Field-Tested)",
        
        # CZ75-Auto
        "CZ75-Auto | Victoria (Field-Tested)", "CZ75-Auto | Victoria (Minimal Wear)",
        "CZ75-Auto | Tacticat (Field-Tested)", "CZ75-Auto | Tacticat (Minimal Wear)",
        "CZ75-Auto | Red Astor (Field-Tested)", "CZ75-Auto | Red Astor (Minimal Wear)",
        "CZ75-Auto | Xiangliu (Field-Tested)", "CZ75-Auto | Xiangliu (Minimal Wear)",
        "CZ75-Auto | Yellow Jacket (Field-Tested)", "CZ75-Auto | Syndicate (Field-Tested)",
        "CZ75-Auto | Emerald (Field-Tested)", "CZ75-Auto | Distressed (Field-Tested)",
        "CZ75-Auto | Pole Position (Field-Tested)", "CZ75-Auto | Imprint (Field-Tested)",
        "CZ75-Auto | Army Sheen (Field-Tested)", "CZ75-Auto | Crimson Web (Field-Tested)",
        "CZ75-Auto | Hexane (Field-Tested)", "CZ75-Auto | Twist (Field-Tested)",
        "CZ75-Auto | Tuxedo (Field-Tested)", "CZ75-Auto | Green Plaid (Field-Tested)",
        "CZ75-Auto | Tigris (Field-Tested)", "CZ75-Auto | Chalice (Field-Tested)",
        
        # Tec-9
        "Tec-9 | Avalanche (Field-Tested)", "Tec-9 | Avalanche (Minimal Wear)",
        "Tec-9 | Fuel Injector (Field-Tested)", "Tec-9 | Fuel Injector (Minimal Wear)",
        "Tec-9 | Isaac (Field-Tested)", "Tec-9 | Isaac (Minimal Wear)",
        "Tec-9 | Re-Entry (Field-Tested)", "Tec-9 | Re-Entry (Minimal Wear)",
        "Tec-9 | Ice Cap (Field-Tested)", "Tec-9 | Toxic (Field-Tested)",
        "Tec-9 | Bamboo Forest (Field-Tested)", "Tec-9 | Red Quartz (Field-Tested)",
        "Tec-9 | Orange Murano (Field-Tested)", "Tec-9 | Sandstorm (Field-Tested)",
        "Tec-9 | Hades (Field-Tested)", "Tec-9 | Decimator (Field-Tested)",
        "Tec-9 | Jambiya (Field-Tested)", "Tec-9 | Urban DDPAT (Field-Tested)",
        "Tec-9 | Groundwater (Field-Tested)", "Tec-9 | Brass (Field-Tested)",
        "Tec-9 | Fubar (Field-Tested)", "Tec-9 | Phoenix Chalk (Field-Tested)",
        "Tec-9 | Brother (Field-Tested)", "Tec-9 | Snek-9 (Field-Tested)",
        
        # R8 Revolver
        "R8 Revolver | Llama Cannon (Field-Tested)", "R8 Revolver | Reboot (Field-Tested)",
        "R8 Revolver | Bone Forged (Field-Tested)", "R8 Revolver | Amber Fade (Field-Tested)",
        "R8 Revolver | Canal Spray (Field-Tested)", "R8 Revolver | Survivalist (Field-Tested)",
        "R8 Revolver | Night (Field-Tested)", "R8 Revolver | Crimson Web (Field-Tested)",
        "R8 Revolver | Banana Cannon (Field-Tested)", "R8 Revolver | Grip (Field-Tested)",
        "R8 Revolver | Memento (Field-Tested)", "R8 Revolver | Desert Brush (Field-Tested)",
        "R8 Revolver | Phoenix Marker (Field-Tested)", "R8 Revolver | Blaze (Field-Tested)",
        "R8 Revolver | Inlay (Field-Tested)", "R8 Revolver | Nitro (Field-Tested)",
        
        # Dual Berettas
        "Dual Berettas | Dualing Dragons (Field-Tested)", "Dual Berettas | Cobra Strike (Field-Tested)",
        "Dual Berettas | Marina (Field-Tested)", "Dual Berettas | Cartel (Field-Tested)",
        "Dual Berettas | Dezastre (Field-Tested)", "Dual Berettas | Balance (Field-Tested)",
        "Dual Berettas | Royal Consorts (Field-Tested)", "Dual Berettas | Heist (Field-Tested)",
        "Dual Berettas | Colony (Field-Tested)", "Dual Berettas | Moon in Libra (Field-Tested)",
        "Dual Berettas | Drift Wood (Field-Tested)", "Dual Berettas | Urban Shock (Field-Tested)",
        "Dual Berettas | Stained (Field-Tested)", "Dual Berettas | Contractor (Field-Tested)",
        "Dual Berettas | Black Limba (Field-Tested)", "Dual Berettas | Twin Turbo (Field-Tested)",
        "Dual Berettas | Elite 1.6 (Field-Tested)", "Dual Berettas | Melondrama (Field-Tested)",
        "Dual Berettas | Ventilators (Field-Tested)", "Dual Berettas | Switch Board (Field-Tested)",
        "Dual Berettas | Pyre (Field-Tested)", "Dual Berettas | Flora Carnivora (Field-Tested)",
    ],

    "🌟 STICKER'LAR": [
        # Stockholm 2021
        "Sticker | Natus Vincere | Stockholm 2021", "Sticker | FaZe Clan | Stockholm 2021",
        "Sticker | G2 Esports | Stockholm 2021", "Sticker | Gambit Esports | Stockholm 2021",
        "Sticker | Team Liquid | Stockholm 2021", "Sticker | FURIA | Stockholm 2021",
        "Sticker | Virtus.pro | Stockholm 2021", "Sticker | Ninjas in Pyjamas | Stockholm 2021",
        "Sticker | Astralis | Stockholm 2021", "Sticker | ENCE | Stockholm 2021",
        "Sticker | Heroic | Stockholm 2021", "Sticker | MOUZ | Stockholm 2021",
        "Sticker | BIG | Stockholm 2021", "Sticker | Evil Geniuses | Stockholm 2021",
        "Sticker | Copenhagen Flames | Stockholm 2021", "Sticker | Entropiq | Stockholm 2021",
        "Sticker | paiN Gaming | Stockholm 2021", "Sticker | Sharks Esports | Stockholm 2021",
        "Sticker | TYLOO | Stockholm 2021", "Sticker | Renegades | Stockholm 2021",
        "Sticker | GODSENT | Stockholm 2021", "Sticker | Movistar Riders | Stockholm 2021",
        "Sticker | Team Spirit | Stockholm 2021", "Sticker | FaZe Clan (Glitter) | Stockholm 2021",
        "Sticker | Natus Vincere (Glitter) | Stockholm 2021", "Sticker | G2 Esports (Glitter) | Stockholm 2021",
        
        # Antwerp 2022
        "Sticker | FaZe Clan | Antwerp 2022", "Sticker | Natus Vincere | Antwerp 2022",
        "Sticker | G2 Esports | Antwerp 2022", "Sticker | Cloud9 | Antwerp 2022",
        "Sticker | FURIA | Antwerp 2022", "Sticker | Team Liquid | Antwerp 2022",
        "Sticker | Vitality | Antwerp 2022", "Sticker | ENCE | Antwerp 2022",
        "Sticker | Heroic | Antwerp 2022", "Sticker | Ninjas in Pyjamas | Antwerp 2022",
        "Sticker | Imperial | Antwerp 2022", "Sticker | BIG | Antwerp 2022",
        "Sticker | MIBR | Antwerp 2022", "Sticker | 9z | Antwerp 2022",
        "Sticker | Bad News Eagles | Antwerp 2022", "Sticker | Eternal Fire | Antwerp 2022",
        "Sticker | forZe | Antwerp 2022", "Sticker | IHC Esports | Antwerp 2022",
        "Sticker | Outsiders | Antwerp 2022", "Sticker | Complexity | Antwerp 2022",
        "Sticker | Team Spirit | Antwerp 2022", "Sticker | Astralis | Antwerp 2022",
        "Sticker | FaZe Clan (Glitter) | Antwerp 2022", "Sticker | Natus Vincere (Glitter) | Antwerp 2022",
        "Sticker | G2 Esports (Glitter) | Antwerp 2022", "Sticker | Vitality (Glitter) | Antwerp 2022",
        
        # Rio 2022
        "Sticker | FURIA | Rio 2022", "Sticker | Natus Vincere | Rio 2022",
        "Sticker | FaZe Clan | Rio 2022", "Sticker | Cloud9 | Rio 2022",
        "Sticker | Team Liquid | Rio 2022", "Sticker | Vitality | Rio 2022",
        "Sticker | Heroic | Rio 2022", "Sticker | MOUZ | Rio 2022",
        "Sticker | BIG | Rio 2022", "Sticker | ENCE | Rio 2022",
        "Sticker | Ninjas in Pyjamas | Rio 2022", "Sticker | Sprout | Rio 2022",
        "Sticker | Bad News Eagles | Rio 2022", "Sticker | 9z | Rio 2022",
        "Sticker | Imperial | Rio 2022", "Sticker | IHC Esports | Rio 2022",
        "Sticker | 00NATION | Rio 2022", "Sticker | fnatic | Rio 2022",
        "Sticker | Grayhound | Rio 2022", "Sticker | Evil Geniuses | Rio 2022",
        "Sticker | FURIA (Glitter) | Rio 2022", "Sticker | Natus Vincere (Glitter) | Rio 2022",
        "Sticker | FaZe Clan (Glitter) | Rio 2022",
        
        # Paris 2023
        "Sticker | Vitality | Paris 2023", "Sticker | G2 Esports | Paris 2023",
        "Sticker | FaZe Clan | Paris 2023", "Sticker | Heroic | Paris 2023",
        "Sticker | Natus Vincere | Paris 2023", "Sticker | Cloud9 | Paris 2023",
        "Sticker | FURIA | Paris 2023", "Sticker | Team Liquid | Paris 2023",
        "Sticker | ENCE | Paris 2023", "Sticker | MOUZ | Paris 2023",
        "Sticker | Monte | Paris 2023", "Sticker | GamerLegion | Paris 2023",
        "Sticker | Apeks | Paris 2023", "Sticker | Into the Breach | Paris 2023",
        "Sticker | 9INE | Paris 2023", "Sticker | paiN Gaming | Paris 2023",
        "Sticker | Fluxo | Paris 2023", "Sticker | The MongolZ | Paris 2023",
        "Sticker | Complexity | Paris 2023", "Sticker | FORZE | Paris 2023",
        "Sticker | BNE | Paris 2023", "Sticker | Grayhound | Paris 2023",
        "Sticker | OG | Paris 2023", "Sticker | Ninjas in Pyjamas | Paris 2023",
        "Sticker | Vitality (Glitter) | Paris 2023", "Sticker | G2 Esports (Glitter) | Paris 2023",
        "Sticker | FaZe Clan (Glitter) | Paris 2023",
        
        # Copenhagen 2024
        "Sticker | Natus Vincere | Copenhagen 2024", "Sticker | FaZe Clan | Copenhagen 2024",
        "Sticker | Team Spirit | Copenhagen 2024", "Sticker | Vitality | Copenhagen 2024",
        "Sticker | G2 Esports | Copenhagen 2024", "Sticker | MOUZ | Copenhagen 2024",
        "Sticker | Cloud9 | Copenhagen 2024", "Sticker | Heroic | Copenhagen 2024",
        "Sticker | Virtus.pro | Copenhagen 2024", "Sticker | Complexity | Copenhagen 2024",
        "Sticker | Eternal Fire | Copenhagen 2024", "Sticker | Imperial | Copenhagen 2024",
        "Sticker | SAW | Copenhagen 2024", "Sticker | ECSTATIC | Copenhagen 2024",
        "Sticker | AMKAL | Copenhagen 2024", "Sticker | Lynn Vision | Copenhagen 2024",
        "Sticker | paiN Gaming | Copenhagen 2024", "Sticker | FURIA | Copenhagen 2024",
        "Sticker | The MongolZ | Copenhagen 2024", "Sticker | ENCE | Copenhagen 2024",
        "Sticker | Apeks | Copenhagen 2024", "Sticker | Legacy | Copenhagen 2024",
        "Sticker | KOI | Copenhagen 2024", "Sticker | 9 Pandas | Copenhagen 2024",
        "Sticker | Natus Vincere (Glitter) | Copenhagen 2024", "Sticker | FaZe Clan (Glitter) | Copenhagen 2024",
        "Sticker | Team Spirit (Glitter) | Copenhagen 2024",
        
        # Berlin 2019
        "Sticker | Natus Vincere | Berlin 2019", "Sticker | Astralis | Berlin 2019",
        "Sticker | FURIA | Berlin 2019", "Sticker | FaZe Clan | Berlin 2019",
        "Sticker | G2 Esports | Berlin 2019", "Sticker | Team Liquid | Berlin 2019",
        "Sticker | Vitality | Berlin 2019", "Sticker | ENCE | Berlin 2019",
        "Sticker | NRG | Berlin 2019", "Sticker | CR4ZY | Berlin 2019",
        "Sticker | mousesports | Berlin 2019", "Sticker | North | Berlin 2019",
        "Sticker | MIBR | Berlin 2019", "Sticker | Renegades | Berlin 2019",
        "Sticker | Grayhound | Berlin 2019", "Sticker | Syman | Berlin 2019",
        "Sticker | DreamEaters | Berlin 2019", "Sticker | forZe | Berlin 2019",
        "Sticker | TYLOO (Foil) | Berlin 2019", "Sticker | Grayhound (Foil) | Berlin 2019",
        "Sticker | Syman (Foil) | Berlin 2019", "Sticker | DreamEaters (Foil) | Berlin 2019",
        "Sticker | Bravado (Foil) | Berlin 2019", "Sticker | forZe (Foil) | Berlin 2019",
        
        # Diğer
        "Sticker | FaZe Clan | Krakow 2017", "Sticker | Natus Vincere | Krakow 2017",
        "Sticker | Astralis | Atlanta 2017", "Sticker | Cloud9 | Boston 2018",
        "Sticker | s1mple (Gold) | Berlin 2019", "Sticker | ZywOo (Gold) | Berlin 2019",
        "Sticker | device (Gold) | Berlin 2019", "Sticker | coldzera (Gold) | Katowice 2019",
        "Sticker | kennyS (Gold) | London 2018", "Sticker | Niko (Gold) | Boston 2018",
        "Sticker | Stewie2K (Gold) | Boston 2018", "Sticker | tarik (Gold) | Boston 2018",
    ],

    "🔫 SMG'LER": [
        # P90
        "P90 | Chopper (Field-Tested)", "P90 | Chopper (Minimal Wear)",
        "P90 | Grim (Field-Tested)", "P90 | Grim (Minimal Wear)",
        "P90 | Module (Field-Tested)", "P90 | Blind Spot (Field-Tested)",
        "P90 | Virus (Field-Tested)", "P90 | Shallow Grave (Field-Tested)",
        "P90 | Elite Build (Field-Tested)", "P90 | Sand Spray (Field-Tested)",
        "P90 | Teardown (Field-Tested)", "P90 | Ancient Earth (Field-Tested)",
        "P90 | Off World (Field-Tested)", "P90 | Traction (Field-Tested)",
        "P90 | Shapewood (Field-Tested)", "P90 | Desert Warfare (Field-Tested)",
        "P90 | Storm (Factory New)", "P90 | Glacier Mesh (Field-Tested)",
        "P90 | Scorched (Field-Tested)", "P90 | Fall Warning (Field-Tested)",
        "P90 | Run and Hide (Field-Tested)", "P90 | Facility Negative (Field-Tested)",
        "P90 | Cocoa Rampage (Field-Tested)", "P90 | Ash Wood (Field-Tested)",
        "P90 | Tiger Pit (Field-Tested)", "P90 | Freight (Field-Tested)",
        "P90 | Nostalgia (Field-Tested)", "P90 | Schematic (Field-Tested)",
        "P90 | Cold Blooded (Field-Tested)", "P90 | Leather (Field-Tested)",
        "P90 | Asiimov (Battle-Scarred)", "P90 | Emerald Dragon (Battle-Scarred)",
        "P90 | Death by Kitty (Battle-Scarred)", "P90 | Trigon (Field-Tested)",
        
        # MAC-10
        "MAC-10 | Neon Rider (Field-Tested)", "MAC-10 | Neon Rider (Minimal Wear)",
        "MAC-10 | Whitefish (Field-Tested)", "MAC-10 | Whitefish (Minimal Wear)",
        "MAC-10 | Tatter (Field-Tested)", "MAC-10 | Curse (Field-Tested)",
        "MAC-10 | Stalker (Field-Tested)", "MAC-10 | Carnivore (Field-Tested)",
        "MAC-10 | Toybox (Field-Tested)", "MAC-10 | Ensnared (Field-Tested)",
        "MAC-10 | Classic Crate (Field-Tested)", "MAC-10 | Saibā Oni (Field-Tested)",
        "MAC-10 | Last Dive (Field-Tested)", "MAC-10 | Button Masher (Field-Tested)",
        "MAC-10 | Heat (Field-Tested)", "MAC-10 | Silver (Factory New)",
        "MAC-10 | Amber Fade (Field-Tested)", "MAC-10 | Ultraviolet (Field-Tested)",
        "MAC-10 | Malachite (Field-Tested)", "MAC-10 | Palm (Field-Tested)",
        "MAC-10 | Indigo (Field-Tested)", "MAC-10 | Candy Apple (Factory New)",
        "MAC-10 | Graven (Battle-Scarred)", "MAC-10 | Pipe Down (Field-Tested)",
        "MAC-10 | Fade (Battle-Scarred)", "MAC-10 | Disco Tech (Battle-Scarred)",
        "MAC-10 | Aloha (Field-Tested)", "MAC-10 | Sienna Damask (Field-Tested)",
        "MAC-10 | Surfwood (Field-Tested)", "MAC-10 | Whitefish (Factory New)",
        
        # MP7
        "MP7 | Nemesis (Field-Tested)", "MP7 | Nemesis (Minimal Wear)",
        "MP7 | Impire (Field-Tested)", "MP7 | Powercore (Field-Tested)",
        "MP7 | Armor Core (Field-Tested)", "MP7 | Abyssal Apparition (Field-Tested)",
        "MP7 | Olive Plaid (Field-Tested)", "MP7 | Guerrilla (Field-Tested)",
        "MP7 | Sunbaked (Field-Tested)", "MP7 | Asterion (Field-Tested)",
        "MP7 | Special Delivery (Field-Tested)", "MP7 | Urban Hazard (Field-Tested)",
        "MP7 | Skulls (Field-Tested)", "MP7 | Gunsmoke (Field-Tested)",
        "MP7 | Groundwater (Field-Tested)", "MP7 | Forest DDPAT (Field-Tested)",
        "MP7 | Orange Peel (Field-Tested)", "MP7 | Army Recon (Field-Tested)",
        "MP7 | Anodized Navy (Factory New)", "MP7 | Full Stop (Field-Tested)",
        "MP7 | Akoben (Field-Tested)", "MP7 | Bloodsport (Battle-Scarred)",
        "MP7 | Fade (Battle-Scarred)", "MP7 | Mischief (Field-Tested)",
        "MP7 | Tall Grass (Field-Tested)", "MP7 | Prey (Field-Tested)",
        "MP7 | Vault Heist (Field-Tested)", "MP7 | Whiteout (Battle-Scarred)",
        
        # MP9
        "MP9 | Airlock (Field-Tested)", "MP9 | Airlock (Minimal Wear)",
        "MP9 | Dark Age (Field-Tested)", "MP9 | Ruby Poison (Field-Tested)",
        "MP9 | Rose Iron (Field-Tested)", "MP9 | Capillary (Field-Tested)",
        "MP9 | Setting Sun (Field-Tested)", "MP9 | Bioleak (Field-Tested)",
        "MP9 | Army Recon (Field-Tested)", "MP9 | Storm (Factory New)",
        "MP9 | Sand Dashed (Field-Tested)", "MP9 | Green Plaid (Field-Tested)",
        "MP9 | Goo (Field-Tested)", "MP9 | Orange Peel (Field-Tested)",
        "MP9 | Dry Season (Field-Tested)", "MP9 | Deadly Poison (Field-Tested)",
        "MP9 | Modest Threat (Field-Tested)", "MP9 | Hydra (Field-Tested)",
        "MP9 | Pandora's Box (Field-Tested)", "MP9 | Featherweight (Field-Tested)",
        "MP9 | Dart (Field-Tested)", "MP9 | Slide (Field-Tested)",
        "MP9 | Sand Scale (Field-Tested)", "MP9 | Music Box (Field-Tested)",
        "MP9 | Black Sand (Field-Tested)", "MP9 | Wild Lily (Battle-Scarred)",
        "MP9 | Hot Rod (Battle-Scarred)", "MP9 | Bulldozer (Battle-Scarred)",
        "MP9 | Food Chain (Field-Tested)", "MP9 | Mount Fuji (Field-Tested)",
        "MP9 | Starlight Protector (Field-Tested)", "MP9 | Stained Glass (Battle-Scarred)",
        
        # PP-Bizon
        "PP-Bizon | Judgement of Anubis (Field-Tested)", "PP-Bizon | Judgement of Anubis (Minimal Wear)",
        "PP-Bizon | Osiris (Field-Tested)", "PP-Bizon | Osiris (Minimal Wear)",
        "PP-Bizon | High Roller (Field-Tested)", "PP-Bizon | Fuel Rod (Field-Tested)",
        "PP-Bizon | Chemical Green (Field-Tested)", "PP-Bizon | Night Riot (Field-Tested)",
        "PP-Bizon | Photic Zone (Field-Tested)", "PP-Bizon | Facility Sketch (Field-Tested)",
        "PP-Bizon | Antique (Field-Tested)", "PP-Bizon | Blue Streak (Battle-Scarred)",
        "PP-Bizon | Cobalt Halftone (Field-Tested)", "PP-Bizon | Bamboo Print (Field-Tested)",
        "PP-Bizon | Brass (Field-Tested)", "PP-Bizon | Water Sigil (Field-Tested)",
        "PP-Bizon | Urban Dashed (Field-Tested)", "PP-Bizon | Irradiated Alert (Field-Tested)",
        "PP-Bizon | Sand Dashed (Field-Tested)", "PP-Bizon | Rust Coat (Field-Tested)",
        "PP-Bizon | Modern Hunter (Field-Tested)", "PP-Bizon | Harvester (Field-Tested)",
        "PP-Bizon | Runic (Field-Tested)", "PP-Bizon | Carbon Fiber (Field-Tested)",
        "PP-Bizon | Candy Apple (Factory New)", "PP-Bizon | Jungle Slipstream (Field-Tested)",
        "PP-Bizon | Lumen (Field-Tested)", "PP-Bizon | Embargo (Field-Tested)",
        "PP-Bizon | Facility Sketch (Factory New)", "PP-Bizon | Blue Streak (Field-Tested)",
        
        # UMP-45
        "UMP-45 | Primal Saber (Field-Tested)", "UMP-45 | Primal Saber (Minimal Wear)",
        "UMP-45 | Briefing (Field-Tested)", "UMP-45 | Arctic Wolf (Field-Tested)",
        "UMP-45 | Bone Pile (Field-Tested)", "UMP-45 | Moonrise (Field-Tested)",
        "UMP-45 | Gunsmoke (Field-Tested)", "UMP-45 | Scaffold (Field-Tested)",
        "UMP-45 | Facility Dark (Field-Tested)", "UMP-45 | Carbon Fiber (Field-Tested)",
        "UMP-45 | Corporal (Field-Tested)", "UMP-45 | Fallout Warning (Field-Tested)",
        "UMP-45 | Grand Prix (Field-Tested)", "UMP-45 | Labyrinth (Field-Tested)",
        "UMP-45 | Exposure (Field-Tested)", "UMP-45 | Delusion (Field-Tested)",
        "UMP-45 | Indigo (Field-Tested)", "UMP-45 | Urban DDPAT (Field-Tested)",
        "UMP-45 | Mudder (Field-Tested)", "UMP-45 | Riot (Field-Tested)",
        "UMP-45 | Caramel (Field-Tested)", "UMP-45 | Blaze (Battle-Scarred)",
        "UMP-45 | Minotaur's Labyrinth (Battle-Scarred)", "UMP-45 | Wild Child (Field-Tested)",
        "UMP-45 | Blaze (Field-Tested)", "UMP-45 | Briefing (Factory New)",
        "UMP-45 | Fade (Field-Tested)", "UMP-45 | Houndstooth (Field-Tested)",
        "UMP-45 | Plastique (Field-Tested)", "UMP-45 | Day Lily (Field-Tested)",
        "UMP-45 | Tiger Moth (Field-Tested)", "UMP-45 | Gunsmoke (Minimal Wear)",
        
        # MP5-SD
        "MP5-SD | Phosphor (Field-Tested)", "MP5-SD | Phosphor (Minimal Wear)",
        "MP5-SD | Gauss (Field-Tested)", "MP5-SD | Gauss (Minimal Wear)",
        "MP5-SD | Kitbash (Field-Tested)", "MP5-SD | Desert Strike (Field-Tested)",
        "MP5-SD | Dirt Drop (Field-Tested)", "MP5-SD | Acid Wash (Field-Tested)",
        "MP5-SD | Bamboo Garden (Field-Tested)", "MP5-SD | Oxide Oasis (Field-Tested)",
        "MP5-SD | Autumn Twilly (Field-Tested)", "MP5-SD | Necro Jr. (Field-Tested)",
        "MP5-SD | Co-Processor (Field-Tested)", "MP5-SD | Agent (Field-Tested)",
    ],
}

# Toplam sayıları yazdır
for kat, items in ALL_ITEMS.items():
    print(f"{kat}: {len(items)} ürün")

print(f"\n✅ TOPLAM: {sum(len(v) for v in ALL_ITEMS.values())} ürün")

# ============================================================
# FİYAT ÇEKİCİ
# ============================================================
class PriceFetcher:
    def __init__(self, method="api"):
        self.method = method
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        self.cache = {}
    
    def get_steam(self, item_name):
        if item_name in self.cache:
            t, p, v = self.cache[item_name]
            if time.time() - t < 300:
                return p, v
        
        time.sleep(random.uniform(1, 3))
        
        try:
            url = "https://steamcommunity.com/market/priceoverview/"
            params = {"appid": 730, "currency": 1, "market_hash_name": item_name}
            r = self.session.get(url, params=params, timeout=15)
            
            if r.status_code == 200:
                data = r.json()
                if data.get("success"):
                    ps = data.get("lowest_price", "")
                    vs = data.get("volume", "")
                    p = float(ps.replace("$", "").replace(",", "").strip()) if ps and "$" in ps else None
                    v = vs.replace(",", "") if vs else "0"
                    if p:
                        self.cache[item_name] = (time.time(), p, v)
                    return p, v
        except:
            pass
        return None, None
    
    def get_csfloat(self, item_name):
        time.sleep(random.uniform(0.5, 1.5))
        try:
            url = "https://csfloat.com/api/v1/listings"
            params = {"market_hash_name": item_name, "limit": 3, "sort_by": "lowest_price"}
            r = self.session.get(url, params=params, timeout=15)
            if r.status_code == 200:
                data = r.json()
                listings = data.get("data", [])
                if listings:
                    prices = [l.get("price", 0) / 100 for l in listings if l.get("price")]
                    if prices:
                        return {"lowest": min(prices), "avg": sum(prices) / len(prices)}
        except:
            pass
        return None

# ============================================================
# GUI
# ============================================================
class FullArbitrageBot:
    def __init__(self, root):
        self.root = root
        self.root.title("🏆 FULL ARBİTRAJ BOTU - Tüm Kategoriler")
        self.root.geometry("800x950")
        
        self.file_path = tk.StringVar()
        self.category_var = tk.StringVar(value="📦 KASALAR")
        self.limit_var = tk.IntVar(value=30)
        self.mode_var = tk.StringVar(value="steam_sell")
        self.method_var = tk.StringVar(value="api")
        
        self.history = HistoryManager()
        self.fetcher = PriceFetcher()
        self.start_time = None
        
        self.setup_gui()
    
    def setup_gui(self):
        cols = [chr(i) for i in range(65, 91)]
        
        # Başlık
        tk.Label(self.root, text="🏆 FULL ARBİTRAJ BOTU", font=("Arial", 16, "bold"), fg="darkblue").pack(pady=10)
        
        total_items = sum(len(v) for v in ALL_ITEMS.values())
        tk.Label(self.root, text=f"📦 {len(ALL_ITEMS)} kategori | {total_items} ürün | 10$ altı", 
                 font=("Arial", 10), fg="green").pack()
        
        # İstatistik
        stats = self.history.get_stats()
        if stats["son_islem"]:
            last = stats["son_islem"]
            tk.Label(self.root, text=f"📊 Son işlem: {last['tarih']} | {last['urun_sayisi']} ürün | {last['sure_dakika']} dk",
                     fg="gray", font=("Arial", 8)).pack()
        
        # Mod seçimi
        mode_frame = LabelFrame(self.root, text="📈 Arbitraj Yönü")
        mode_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Radiobutton(mode_frame, text="📥 Steam'de SAT (CSFloat'tan AL) - EN KARLI", 
                       variable=self.mode_var, value="steam_sell",
                       font=("Arial", 10, "bold")).pack(anchor="w", padx=10, pady=2)
        tk.Radiobutton(mode_frame, text="📤 CSFloat'ta SAT (Steam'den AL)", 
                       variable=self.mode_var, value="csfloat_sell",
                       font=("Arial", 10)).pack(anchor="w", padx=10, pady=2)
        
        # Yöntem
        method_frame = LabelFrame(self.root, text="⚙️ Fiyat Çekme Yöntemi")
        method_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Radiobutton(method_frame, text="API (Hızlı)", variable=self.method_var, value="api").pack(side="left", padx=10)
        tk.Radiobutton(method_frame, text="Scraping (Yavaş - Güvenli)", variable=self.method_var, value="scraping").pack(side="left", padx=10)
        
        # Dosya
        file_frame = tk.Frame(self.root)
        file_frame.pack(pady=10)
        
        def select_file():
            path = filedialog.askopenfilename(filetypes=[("Excel", "*.xlsx")])
            if path:
                self.file_path.set(path)
                wb = openpyxl.load_workbook(path)
                self.sheet_combo['values'] = wb.sheetnames
                self.sheet_combo.current(0)
        
        tk.Button(file_frame, text="📁 Excel Seç", command=select_file,
                  font=("Arial", 10, "bold"), bg="lightblue").pack(side="left", padx=5)
        self.sheet_combo = Combobox(file_frame, width=20)
        self.sheet_combo.pack(side="left", padx=5)
        
        # Kategori + Limit
        cat_frame = tk.Frame(self.root)
        cat_frame.pack(pady=10)
        
        tk.Label(cat_frame, text="Kategori:").pack(side="left", padx=5)
        cat_combo = Combobox(cat_frame, textvariable=self.category_var, 
                            values=list(ALL_ITEMS.keys()), width=20, state="readonly")
        cat_combo.pack(side="left", padx=5)
        
        tk.Label(cat_frame, text="Limit:").pack(side="left", padx=5)
        tk.Spinbox(cat_frame, from_=5, to=500, increment=5, 
                   textvariable=self.limit_var, width=8).pack(side="left", padx=5)
        
        # Kategori değişince ürün sayısını göster
        def update_count(*args):
            cat = self.category_var.get()
            count = len(ALL_ITEMS.get(cat, []))
            self.cat_count_label.config(text=f"({count} ürün mevcut)")
        
        self.category_var.trace("w", update_count)
        self.cat_count_label = tk.Label(cat_frame, text="", fg="gray")
        self.cat_count_label.pack(side="left", padx=5)
        update_count()
        
        # Sütunlar
        col_frame = LabelFrame(self.root, text="📋 Sütun Ayarları")
        col_frame.pack(fill="x", padx=10, pady=10)
        
        configs = [
            ("Ürün:", "col_item", "A"),
            ("Steam $:", "col_steam", "B"),
            ("CSFloat $:", "col_csfloat", "C"),
            ("Kar $:", "col_profit", "D"),
            ("Kar %:", "col_pct", "E"),
            ("Hacim:", "col_volume", "F"),
        ]
        
        self.col_vars = {}
        for i, (label, key, default) in enumerate(configs):
            tk.Label(col_frame, text=label).grid(row=i//3, column=(i%3)*2, padx=3, pady=2, sticky="e")
            var = Combobox(col_frame, values=cols, width=5, state="readonly")
            var.grid(row=i//3, column=(i%3)*2+1, padx=3, pady=2)
            var.set(default)
            self.col_vars[key] = var
        
        # Progress
        self.progress = Progressbar(self.root, length=600)
        self.progress.pack(pady=10)
        
        # Bilgi satırı
        info_frame = tk.Frame(self.root)
        info_frame.pack(pady=5)
        
        self.pct_label = tk.Label(info_frame, text="% 0", font=("Arial", 14, "bold"), fg="darkblue")
        self.pct_label.pack(side="left", padx=10)
        
        self.time_label = tk.Label(info_frame, text="⏱️ --:--", font=("Arial", 10), fg="orange")
        self.time_label.pack(side="left", padx=10)
        
        self.eta_label = tk.Label(info_frame, text="Kalan: --:--", font=("Arial", 10), fg="gray")
        self.eta_label.pack(side="left", padx=10)
        
        self.status_label = tk.Label(self.root, text="Hazır", fg="green", font=("Arial", 9))
        self.status_label.pack()
        
        # Buton
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="🚀 BAŞLAT", command=self.start,
                  bg="darkblue", fg="white", font=("Arial", 14, "bold"),
                  padx=30, pady=10).pack(side="left", padx=5)
        
        tk.Button(btn_frame, text="📋 Geçmiş", command=self.show_history,
                  bg="gray", fg="white", font=("Arial", 10),
                  padx=15, pady=10).pack(side="left", padx=5)
    
    def show_history(self):
        """İşlem geçmişini göster"""
        history = self.history.get_last_operations(10)
        
        if not history:
            messagebox.showinfo("Geçmiş", "Henüz işlem yapılmadı.")
            return
        
        msg = "📋 SON 10 İŞLEM:\n\n"
        for i, h in enumerate(history, 1):
            msg += f"{i}. {h['tarih']}\n"
            msg += f"   Mod: {h['mod']} | Kategori: {h['kategori']}\n"
            msg += f"   Ürün: {h['urun_sayisi']} | Karlı: {h['karli_urun']}\n"
            msg += f"   Süre: {h['sure_dakika']} dk | Yöntem: {h['yontem']}\n\n"
        
        stats = self.history.get_stats()
        msg += f"📊 TOPLAM: {stats['toplam_islem']} işlem | {stats['toplam_karli']} karlı ürün"
        
        messagebox.showinfo("İşlem Geçmişi", msg)
    
    def start(self):
        if not self.file_path.get():
            messagebox.showerror("Hata", "Excel dosyası seçin!")
            return
        
        items = ALL_ITEMS.get(self.category_var.get(), [])[:self.limit_var.get()]
        
        # Süre tahmini
        delay = 2 if self.method_var.get() == "api" else 4
        est_seconds = len(items) * delay * 2  # Steam + CSFloat
        est_minutes = est_seconds / 60
        
        msg = f"""📊 İŞLEM ÖZETİ:
        
📦 Kategori: {self.category_var.get()}
🔢 Ürün Sayısı: {len(items)}
📈 Mod: {'Steam\'de SAT' if self.mode_var.get() == 'steam_sell' else 'CSFloat\'ta SAT'}
⚙️ Yöntem: {self.method_var.get().upper()}

⏱️ Tahmini Süre: {est_minutes:.1f} dakika ({int(est_seconds)} saniye)
💰 Steam vergisi: %15 (otomatik düşülür)
💳 CSFloat komisyonu: %5 (otomatik düşülür)

Devam edilsin mi?"""
        
        if messagebox.askyesno("⏱️ Onay", msg):
            self.fetcher = PriceFetcher(method=self.method_var.get())
            self.start_time = time.time()
            threading.Thread(target=self.run, args=(items, est_seconds), daemon=True).start()
    
    def run(self, items, est_seconds):
        try:
            wb = openpyxl.load_workbook(self.file_path.get())
            ws = wb[self.sheet_combo.get()]
            
            # Başlıklar
            headers = {
                "col_item": "Ürün", "col_steam": "Steam $",
                "col_csfloat": "CSFloat $", "col_profit": "Kar $",
                "col_pct": "Kar %", "col_volume": "Hacim"
            }
            for key, header in headers.items():
                ws[f"{self.col_vars[key].get()}1"] = header
            
            mode = self.mode_var.get()
            total = len(items)
            results = []
            profit_count = 0
            steam_ok = 0
            csfloat_ok = 0
            
            for i, item_name in enumerate(items):
                elapsed = time.time() - self.start_time
                remaining = max(0, est_seconds - elapsed)
                
                self.status_label.config(text=f"[{i+1}/{total}] {item_name[:50]}")
                
                # Süre güncelle
                elapsed_str = f"{int(elapsed//60):02d}:{int(elapsed%60):02d}"
                remaining_str = f"{int(remaining//60):02d}:{int(remaining%60):02d}"
                self.time_label.config(text=f"⏱️ Geçen: {elapsed_str}")
                self.eta_label.config(text=f"⏳ Kalan: {remaining_str}")
                
                # Fiyatları çek
                steam_price, volume = self.fetcher.get_steam(item_name)
                if steam_price: steam_ok += 1
                
                csfloat_data = self.fetcher.get_csfloat(item_name)
                if csfloat_data: csfloat_ok += 1
                
                # Kar hesapla
                profit = None
                profit_pct = None
                
                if steam_price and csfloat_data:
                    if mode == "steam_sell":
                        steam_net = steam_price * 0.85
                        profit = steam_net - csfloat_data["lowest"]
                        if csfloat_data["lowest"] > 0:
                            profit_pct = (profit / csfloat_data["lowest"]) * 100
                    else:
                        csfloat_net = csfloat_data["lowest"] * 0.95
                        profit = csfloat_net - steam_price
                        if steam_price > 0:
                            profit_pct = (profit / steam_price) * 100
                    
                    if profit and profit > 0:
                        profit_count += 1
                
                results.append({
                    "item": item_name,
                    "steam": steam_price,
                    "csfloat": csfloat_data,
                    "volume": volume,
                    "profit": profit,
                    "profit_pct": profit_pct
                })
                
                # Progress
                self.progress["value"] = i + 1
                self.progress["maximum"] = total
                self.pct_label.config(text=f"% {int(((i+1)/total)*100)}")
                
                self.root.update_idletasks()
            
            # Excel'e yaz
            for i, r in enumerate(results):
                row = i + 2
                
                ws[f"{self.col_vars['col_item'].get()}{row}"] = r["item"]
                ws[f"{self.col_vars['col_steam'].get()}{row}"] = f"${r['steam']:.2f}" if r["steam"] else "---"
                
                if r["csfloat"]:
                    ws[f"{self.col_vars['col_csfloat'].get()}{row}"] = f"${r['csfloat']['lowest']:.2f}"
                else:
                    ws[f"{self.col_vars['col_csfloat'].get()}{row}"] = "---"
                
                if r["profit"] is not None:
                    ws[f"{self.col_vars['col_profit'].get()}{row}"] = f"${r['profit']:.2f}"
                    ws[f"{self.col_vars['col_pct'].get()}{row}"] = f"%{r['profit_pct']:.1f}"
                    
                    if r["profit_pct"] > 15:
                        color = "00FF00"  # Çok karlı
                    elif r["profit_pct"] > 5:
                        color = "92D050"  # Karlı
                    elif r["profit_pct"] > 0:
                        color = "FFFF00"  # Az karlı
                    else:
                        color = "FF9999"  # Zarar
                    
                    ws[f"{self.col_vars['col_pct'].get()}{row}"].fill = openpyxl.styles.PatternFill(
                        start_color=color, end_color=color, fill_type="solid"
                    )
                else:
                    ws[f"{self.col_vars['col_profit'].get()}{row}"] = "---"
                    ws[f"{self.col_vars['col_pct'].get()}{row}"] = "---"
                
                ws[f"{self.col_vars['col_volume'].get()}{row}"] = r["volume"] if r["volume"] else "---"
            
            wb.save(self.file_path.get())
            
            # İşlem geçmişine kaydet
            elapsed = time.time() - self.start_time
            self.history.add(
                mode=mode,
                category=self.category_var.get(),
                item_count=len(results),
                profit_count=profit_count,
                duration=elapsed,
                method=self.method_var.get()
            )
            
            elapsed_str = f"{int(elapsed//60)}dk {int(elapsed%60)}sn"
            
            self.progress["value"] = 0
            self.pct_label.config(text="% 100")
            self.time_label.config(text="⏱️ --:--")
            self.eta_label.config(text="✅ Tamamlandı!")
            
            messagebox.showinfo("✅ BAŞARILI!", 
                f"📊 SONUÇLAR:\n\n"
                f"📦 Toplam: {len(results)} ürün\n"
                f"✅ Steam: {steam_ok} fiyat\n"
                f"✅ CSFloat: {csfloat_ok} fiyat\n"
                f"💰 Karlı (>$0): {profit_count} ürün\n"
                f"⏱️ Süre: {elapsed_str}\n\n"
                f"📋 İşlem geçmişine kaydedildi!")
            
        except Exception as e:
            write_log(f"HATA: {e}")
            messagebox.showerror("Hata", str(e))

# ============================================================
# BAŞLAT
# ============================================================
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🏆 FULL ARBİTRAJ BOTU BAŞLATILDI")
    print(f"📦 Toplam: {sum(len(v) for v in ALL_ITEMS.values())} ürün")
    print("="*60 + "\n")
    
    root = tk.Tk()
    app = FullArbitrageBot(root)
    root.mainloop()