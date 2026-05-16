import random
import json
import os
from datetime import datetime
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

DATA_FILE = "players.json"
SHOP_FILE = "shop.json"
MAX_LEVEL = 70

# ──────────────────────────────────────────────
# 📁 РАБОТА С JSON
# ──────────────────────────────────────────────
def load_json(path):
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_players():
    return load_json(DATA_FILE)

def save_players(data):
    save_json(DATA_FILE, data)

# ──────────────────────────────────────────────
# 🎲 ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ──────────────────────────────────────────────
def get_level(exp):
    level = 0
    needed = 1000
    while exp >= needed and level < MAX_LEVEL:
        exp -= needed
        level += 1
        needed = int(1000 * (level + 1) * 1.2)
    return min(level, MAX_LEVEL)

def exp_for_next_level(level):
    if level >= MAX_LEVEL:
        return 0
    return int(1000 * (level + 1) * 1.2)

def calc_hp(level):
    return 100 + level * 25

def calc_mp(level):
    if level < 3:
        return 0
    return 50 + (level - 2) * 20

def calc_agi(level):
    return 5 + level * 2

def calc_str(level):
    return 5 + level * 3

def get_player_stats(items, level):
    hp = calc_hp(level)
    mp = calc_mp(level)
    agi = calc_agi(level)
    strength = calc_str(level)
    set_counts = {}
    for item_name in items:
        for it in ALL_ITEMS:
            if it["name"] == item_name:
                hp += it.get("hp", 0)
                mp += it.get("mp", 0)
                agi += it.get("agi", 0)
                strength += it.get("str", 0)
                if it.get("set"):
                    set_counts[it["set"]] = set_counts.get(it["set"], 0) + 1
    for set_name, bonus in SET_BONUSES.items():
        needed = bonus["parts"]
        if set_counts.get(set_name, 0) >= needed:
            strength += bonus["str"]
            agi += bonus["agi"]
            hp += bonus["hp"]
    return {"hp": hp, "max_hp": hp, "mp": mp, "max_mp": mp, "agi": agi, "str": strength, "level": level}

def dodge_chance(attacker_agi, defender_agi):
    diff = attacker_agi - defender_agi
    chance = 5 + diff * 2
    return max(5, min(50, chance))

def calc_win_chance(player_str, enemy_str, player_agi, enemy_agi):
    base = 50 + (player_str - enemy_str) * 2
    base = max(5, min(95, base))
    return base

# ──────────────────────────────────────────────
# 👹 МОНСТРЫ (30 шт) — [имя, уровень, опыт, hp, str, agi]
# ──────────────────────────────────────────────
MONSTERS = [
    # Уровень 1
    ("Слизень-молокосос", 1, 60, 40, 3, 5),
    ("Курица-переросток", 1, 60, 35, 4, 6),
    ("Крысан-сеноед", 1, 60, 45, 3, 4),
    # Уровень 2
    ("Злобный гусь", 2, 120, 50, 5, 8),
    ("Петух-спартанец", 2, 120, 45, 6, 9),
    ("Индюк-истерик", 2, 120, 55, 4, 7),
    # Уровень 3
    ("Сенной голем", 3, 180, 70, 7, 6),
    ("Доярка-берсерк", 3, 180, 65, 8, 8),
    ("Плесневелый творожник", 3, 180, 80, 6, 5),
    # Уровень 4
    ("Тыква-мутант", 4, 240, 90, 9, 7),
    ("Кабачок-удушитель", 4, 240, 85, 8, 9),
    ("Крот-землерой", 4, 240, 75, 10, 6),
    # Уровень 5
    ("Кабан-тяжеловес", 5, 300, 110, 11, 8),
    ("Трактор-беглец", 5, 300, 130, 12, 5),
    ("Пёс-цепной", 5, 300, 100, 10, 12),
    # Уровень 6
    ("Волк-одиночка", 6, 360, 130, 13, 10),
    ("Жуткое пугало", 6, 360, 120, 12, 11),
    ("Леший-браконьер", 6, 360, 140, 14, 9),
    # Уровень 7
    ("Кикимора-доярка", 7, 420, 150, 15, 12),
    ("Жаба-переросток", 7, 420, 170, 14, 8),
    ("Тиновый змей", 7, 420, 140, 16, 14),
    # Уровень 8
    ("Горный тролль", 8, 480, 180, 17, 10),
    ("Каменный баран", 8, 480, 200, 18, 8),
    ("Лавинный козёл", 8, 480, 160, 16, 16),
    # Уровень 9
    ("Степной бизон", 9, 540, 210, 19, 11),
    ("Пыльный смерч", 9, 540, 190, 18, 15),
    ("Ковбой-неудачник", 9, 540, 220, 20, 12),
    # Уровень 10
    ("Чёрный буйвол", 10, 600, 250, 22, 13),
    ("Призрачный пастух", 10, 600, 230, 21, 16),
    ("Рогатый колосс", 10, 600, 270, 23, 10),
]

# 👑 БОССЫ: [имя, уровень, опыт, шанс_в_%, hp, str, agi, gold, кол-во_вещей, простые%, редкие%, эпик%, легенд%]
BOSSES = [
    ("Старый бык-отшельник", 3, 500, 15, 120, 15, 8, 50, 2, 55, 25, 15, 5),
    ("Бешеный бидон с молоком", 5, 800, 10, 200, 20, 10, 100, 2, 45, 30, 18, 7),
    ("Комбайн-ветеран", 7, 1200, 8, 300, 28, 12, 180, 3, 35, 35, 20, 10),
    ("Хозяин фермы (тёмный)", 9, 2000, 5, 450, 35, 15, 280, 3, 20, 40, 25, 15),
    ("ЗАДЕРЖАВШИЙСЯ КОМБАЙН АПОКАЛИПСИСА", 15, 5000, 7, 800, 55, 22, 500, 4, 10, 45, 25, 20),
]

# 🌍 ЛОКАЦИИ
LOCATIONS = [
    "Заливной луг", "Птичий двор", "Тёмный сарай", "Грядки с кукурузой",
    "Старая мельница", "Лес за фермой", "Заброшенный амбар",
    "Козья тропа", "Пастбище у холмов", "Трасса №66 (закат)",
    "Поле битвы", "Болотная топь", "Горное ущелье",
    "Степной горизонт", "Забытый колодец", "Мрачный хлев",
    "Ледяное пастбище", "Туманное поле", "Скалистый перевал", "Склад зерна"
]

# ──────────────────────────────────────────────
# 🎒 ПРЕДМЕТЫ (шмотки, оружие, сеты)
# ──────────────────────────────────────────────
ALL_ITEMS = [
    # ПРОСТЫЕ (белые)
    {"name": "Соломенная шляпа", "slot": "head", "set": None, "str": 1, "agi": 0, "hp": 0, "mp": 0, "rarity": "simple"},
    {"name": "Кожаная жилетка", "slot": "body", "set": None, "str": 2, "agi": 0, "hp": 5, "mp": 0, "rarity": "simple"},
    {"name": "Резиновые сапоги", "slot": "legs", "set": None, "str": 1, "agi": 1, "hp": 0, "mp": 0, "rarity": "simple"},
    {"name": "Вилы", "slot": "weapon", "set": None, "str": 3, "agi": 0, "hp": 0, "mp": 0, "rarity": "simple"},
    {"name": "Кепка дальнобойщика", "slot": "head", "set": None, "str": 1, "agi": 1, "hp": 5, "mp": 0, "rarity": "simple"},
    {"name": "Пончо из мешковины", "slot": "body", "set": None, "str": 2, "agi": 0, "hp": 10, "mp": 0, "rarity": "simple"},
    {"name": "Сандалии отшельника", "slot": "legs", "set": None, "str": 0, "agi": 2, "hp": 0, "mp": 5, "rarity": "simple"},
    {"name": "Деревянный щит", "slot": "body", "set": None, "str": 0, "agi": 0, "hp": 15, "mp": 0, "rarity": "simple"},
    {"name": "Ржавый серп", "slot": "weapon", "set": None, "str": 2, "agi": 2, "hp": 0, "mp": 0, "rarity": "simple"},
    # РЕДКИЕ (синие)
    {"name": "Броня из покрышек", "slot": "body", "set": None, "str": 3, "agi": 1, "hp": 15, "mp": 0, "rarity": "rare"},
    {"name": "Копытные ботинки", "slot": "legs", "set": None, "str": 2, "agi": 2, "hp": 10, "mp": 0, "rarity": "rare"},
    {"name": "Бейсбольная бита", "slot": "weapon", "set": None, "str": 5, "agi": 1, "hp": 0, "mp": 0, "rarity": "rare"},
    {"name": "Рогатый шлем", "slot": "head", "set": None, "str": 3, "agi": 1, "hp": 10, "mp": 0, "rarity": "rare"},
    {"name": "Колокольчик силы", "slot": "body", "set": None, "str": 4, "agi": 0, "hp": 20, "mp": 0, "rarity": "rare"},
    {"name": "Подкова удачи", "slot": "legs", "set": None, "str": 1, "agi": 3, "hp": 0, "mp": 10, "rarity": "rare"},
    {"name": "Шерстяная броня", "slot": "body", "set": None, "str": 2, "agi": 1, "hp": 25, "mp": 5, "rarity": "rare"},
    {"name": "Топор лесоруба", "slot": "weapon", "set": None, "str": 4, "agi": 2, "hp": 5, "mp": 0, "rarity": "rare"},
    # ЭПИЧЕСКИЕ (фиолетовые)
    {"name": "Бензопила «Друг лесника»", "slot": "weapon", "set": None, "str": 7, "agi": 1, "hp": 0, "mp": 0, "rarity": "epic"},
    {"name": "Лом «Вскрыватель»", "slot": "weapon", "set": None, "str": 6, "agi": 2, "hp": 10, "mp": 0, "rarity": "epic"},
    {"name": "Золотые подковы", "slot": "legs", "set": None, "str": 3, "agi": 4, "hp": 15, "mp": 10, "rarity": "epic"},
    {"name": "Амулет пастуха", "slot": "body", "set": None, "str": 3, "agi": 2, "hp": 20, "mp": 15, "rarity": "epic"},
    {"name": "Плащ из шерсти горного барана", "slot": "body", "set": None, "str": 4, "agi": 3, "hp": 25, "mp": 0, "rarity": "epic"},
    {"name": "Кнут укротителя", "slot": "weapon", "set": None, "str": 5, "agi": 3, "hp": 0, "mp": 10, "rarity": "epic"},
    {"name": "Шлем вожака стада", "slot": "head", "set": None, "str": 4, "agi": 3, "hp": 15, "mp": 5, "rarity": "epic"},
    {"name": "Поножи быстрого бега", "slot": "legs", "set": None, "str": 2, "agi": 5, "hp": 10, "mp": 10, "rarity": "epic"},
    # ЛЕГЕНДАРНЫЕ (золотые)
    {"name": "Бидон берсерка", "slot": "body", "set": None, "str": 6, "agi": 2, "hp": 40, "mp": 20, "rarity": "legendary"},
    {"name": "Секира бычьей ярости", "slot": "weapon", "set": None, "str": 9, "agi": 1, "hp": 20, "mp": 0, "rarity": "legendary"},
    {"name": "Шлем дальнозоркого", "slot": "head", "set": None, "str": 5, "agi": 5, "hp": 25, "mp": 15, "rarity": "legendary"},
    {"name": "Сапоги-скороходы", "slot": "legs", "set": None, "str": 3, "agi": 7, "hp": 10, "mp": 10, "rarity": "legendary"},
    {"name": "Кольчуга великого быка", "slot": "body", "set": None, "str": 7, "agi": 3, "hp": 50, "mp": 0, "rarity": "legendary"},
    # 🧥 СЕТ ПАСТУХА (4 части)
    {"name": "Посох пастуха", "slot": "weapon", "set": "Пастух", "str": 4, "agi": 2, "hp": 5, "mp": 10, "rarity": "simple"},
    {"name": "Плащ пастуха", "slot": "body", "set": "Пастух", "str": 3, "agi": 1, "hp": 10, "mp": 5, "rarity": "simple"},
    {"name": "Шляпа пастуха", "slot": "head", "set": "Пастух", "str": 2, "agi": 1, "hp": 5, "mp": 5, "rarity": "simple"},
    {"name": "Сапоги пастуха", "slot": "legs", "set": "Пастух", "str": 2, "agi": 2, "hp": 5, "mp": 0, "rarity": "simple"},
    # 🥛 СЕТ ДОЯРКИ (4 части)
    {"name": "Ведро берсерка", "slot": "weapon", "set": "Доярка", "str": 5, "agi": 0, "hp": 10, "mp": 20, "rarity": "rare"},
    {"name": "Фартук доярки", "slot": "body", "set": "Доярка", "str": 3, "agi": 2, "hp": 20, "mp": 10, "rarity": "rare"},
    {"name": "Косынка доярки", "slot": "head", "set": "Доярка", "str": 2, "agi": 3, "hp": 5, "mp": 15, "rarity": "rare"},
    {"name": "Боты доярки", "slot": "legs", "set": "Доярка", "str": 2, "agi": 2, "hp": 15, "mp": 5, "rarity": "rare"},
    # 🐂 СЕТ МИНОТАВРА (5 частей)
    {"name": "Топор Минотавра", "slot": "weapon", "set": "Минотавр", "str": 8, "agi": 0, "hp": 30, "mp": 0, "rarity": "legendary"},
    {"name": "Броня Минотавра", "slot": "body", "set": "Минотавр", "str": 6, "agi": 1, "hp": 50, "mp": 0, "rarity": "legendary"},
    {"name": "Шлем Минотавра", "slot": "head", "set": "Минотавр", "str": 5, "agi": 2, "hp": 25, "mp": 10, "rarity": "epic"},
    {"name": "Поножи Минотавра", "slot": "legs", "set": "Минотавр", "str": 4, "agi": 3, "hp": 20, "mp": 10, "rarity": "epic"},
    {"name": "Кольцо Минотавра", "slot": "body", "set": "Минотавр", "str": 5, "agi": 4, "hp": 15, "mp": 15, "rarity": "epic"},
]

SET_BONUSES = {
    "Пастух": {"parts": 4, "str": 8, "agi": 5, "hp": 30, "desc": "🧥 Сет Пастуха собран! +8 силы, +5 ловкости, +30 HP"},
    "Доярка": {"parts": 4, "str": 6, "agi": 6, "hp": 40, "desc": "🥛 Сет Доярки собран! +6 силы, +6 ловкости, +40 HP"},
    "Минотавр": {"parts": 5, "str": 15, "agi": 8, "hp": 80, "desc": "🐂 Сет Главного Минотавра на Деревне собран! +15 силы, +8 ловкости, +80 HP"},
}

STARTER_ITEMS = ["Соломенная шляпа", "Кожаная жилетка", "Резиновые сапоги", "Вилы"]
STARTER_CONSUMABLES = {"Молоко бычары": 3, "Полевой цветок": 3}

SHOP_ITEMS = [
    ("Зелье мощи (+20% к силе на 1 бой)", 200, 99),
    ("Счастливая подкова (защита от потери предмета)", 500, 20),
    ("Свиток призыва босса", 1000, 10),
    ("Молоко бычары (+50% HP)", 150, 50),
    ("Полевой цветок (+50% MP)", 150, 50),
    ("Амулет фарта (+10% к шансу найти легендарный предмет)", 400, 15),
]

# ──────────────────────────────────────────────
# 🔮 МАГИЯ (22 заклинания)
# ──────────────────────────────────────────────
SPELLS = {
    "Огненный плевок":           {"level": 3,  "mp_cost": 15, "dmg": 30, "desc": "Плюётся огнём. +30 урона"},
    "Ледяное копыто":            {"level": 5,  "mp_cost": 20, "dmg": 45, "desc": "Удар копытом с морозом. +45 урона"},
    "Щит из сена":               {"level": 7,  "mp_cost": 25, "dmg": 0,  "desc": "Поглощает 30% урона на 1 ход"},
    "Рёв быка":                  {"level": 10, "mp_cost": 30, "dmg": 60, "desc": "Оглушающий рёв. +60 урона"},
    "Молочный дождь":            {"level": 13, "mp_cost": 35, "dmg": 0,  "desc": "Восстанавливает 40% HP"},
    "Молния с рогов":            {"level": 17, "mp_cost": 40, "dmg": 80, "desc": "Разряд молнии. +80 урона"},
    "Пыльное облако":            {"level": 22, "mp_cost": 50, "dmg": 40, "desc": "-10 ловкости врагу на 2 хода. +40 урона"},
    "Ядовитый силос":            {"level": 28, "mp_cost": 60, "dmg": 100,"desc": "+100 урона + яд (20/ход, 3 хода)"},
    "Землетрясение копыт":       {"level": 35, "mp_cost": 70, "dmg": 130,"desc": "Сотрясает землю. +130 урона"},
    "Призыв стада":              {"level": 42, "mp_cost": 85, "dmg": 160,"desc": "Духи предков-быков. +160 урона"},
    "Бычий апокалипсис":         {"level": 50, "mp_cost": 100,"dmg": 220,"desc": "УЛЬТИМАТИВНАЯ АТАКА. +220 урона"},
    "Копытный таран":            {"level": 15, "mp_cost": 35, "dmg": 65, "desc": "Мощный удар копытом. +65 урона"},
    "Вихрь рогов":               {"level": 20, "mp_cost": 45, "dmg": 75, "desc": "Вращение с рогами. +75 урона"},
    "Гравитационное мычание":    {"level": 25, "mp_cost": 55, "dmg": 90, "desc": "Замедляет врага. +90 урона"},
    "Покровительство Луны":      {"level": 30, "mp_cost": 60, "dmg": 0,  "desc": "Восстанавливает 50% HP и +10 к ловкости"},
    "Пламя бычьей души":         {"level": 33, "mp_cost": 65, "dmg": 110,"desc": "Огненный столб. +110 урона"},
    "Ледяное дыхание":           {"level": 38, "mp_cost": 70, "dmg": 120,"desc": "Замораживает врага. +120 урона"},
    "Цепные молнии":             {"level": 40, "mp_cost": 75, "dmg": 140,"desc": "Молнии бьют по площади. +140 урона"},
    "Песчаная буря":             {"level": 45, "mp_cost": 85, "dmg": 150,"desc": "Ослепляет врага. +150 урона"},
    "Коровий реквием":           {"level": 48, "mp_cost": 90, "dmg": 180,"desc": "Звуковая атака. +180 урона"},
    "Длань пастуха":             {"level": 55, "mp_cost": 120,"dmg": 260,"desc": "Призыв божественного пастуха. +260 урона"},
    "Армагеддон бычары":         {"level": 60, "mp_cost": 150,"dmg": 320,"desc": "КОНЕЦ СВЕТА ПО-БЫЧАРСКИ. +320 урона"},
}

def get_available_spells(level):
    return {name: data for name, data in SPELLS.items() if level >= data["level"]}

def cast_spell(spell_name, player_stats, enemy_hp):
    if spell_name not in SPELLS:
        return None, "❌ Заклинание не найдено."
    spell = SPELLS[spell_name]
    if player_stats["level"] < spell["level"]:
        return None, f"❌ Нужен {spell['level']} уровень."
    if player_stats["mp"] < spell["mp_cost"]:
        return None, f"❌ Мало маны. Нужно {spell['mp_cost']}, у тебя {player_stats['mp']}."
    player_stats["mp"] -= spell["mp_cost"]
    dmg = spell["dmg"]
    if dmg > 0:
        new_hp = enemy_hp - dmg
        if new_hp <= 0:
            return True, f"💀 Заклинание «{spell_name}» наносит {dmg} урона! Враг повержен!"
        return False, f"🔮 «{spell_name}» наносит {dmg} урона! У врага {new_hp} HP."
    elif spell_name == "Молочный дождь" or spell_name == "Покровительство Луны":
        heal_pct = 40 if spell_name == "Молочный дождь" else 50
        heal = int(player_stats["max_hp"] * heal_pct / 100)
        player_stats["hp"] = min(player_stats["max_hp"], player_stats["hp"] + heal)
        if spell_name == "Покровительство Луны":
            player_stats["agi"] += 10
        return "healed", f"🥛 Восстановлено {heal} HP! Текущее HP: {player_stats['hp']}/{player_stats['max_hp']}"
    elif spell_name == "Щит из сена":
        return "shielded", f"🛡️ Щит из сена активирован! Урон снижен на 30%."
    return None, "❓ Неизвестный эффект."

# ──────────────────────────────────────────────
# 🎒 ГЕНЕРАЦИЯ ЛУТА С БОССА
# ──────────────────────────────────────────────
def generate_boss_loot(boss):
    loot = []
    count = boss[7]
    for _ in range(count):
        roll = random.randint(1, 100)
        cum = 0
        rarity = "simple"
        for r, chance in [("simple", boss[8]), ("rare", boss[9]), ("epic", boss[10]), ("legendary", boss[11])]:
            cum += chance
            if roll <= cum:
                rarity = r
                break
        pool = [it for it in ALL_ITEMS if it["rarity"] == rarity]
        if pool:
            loot.append(random.choice(pool)["name"])
    return loot

# ──────────────────────────────────────────────
# ⚔️ БОЙ
# ──────────────────────────────────────────────
def do_battle(player_name, enemy_name, enemy_level, enemy_hp, enemy_str, enemy_agi, enemy_exp, is_boss, boss_data, spell_name=None):
    players = load_players()
    if player_name not in players:
        return {"response": "❌ Создай персонажа через !приключение"}

    p = players[player_name]
    p["level"] = get_level(p["exp"])
    stats = get_player_stats(p.get("items", []), p["level"])
    stats["hp"] = p.get("current_hp", stats["max_hp"])
    stats["mp"] = p.get("current_mp", stats["max_mp"])

    if p.get("power_boost"):
        stats["str"] = int(stats["str"] * 1.2)
        p["power_boost"] = False

    location = random.choice(LOCATIONS)
    msg = f"📍 {player_name} в «{location}» встречает {'💀 БОССА' if is_boss else '👹 монстра'} «{enemy_name}» (ур.{enemy_level}, HP:{enemy_hp}).\n"

    # Магия перед боем
    if spell_name:
        result, spell_msg = cast_spell(spell_name, stats, enemy_hp)
        msg += spell_msg + "\n"
        if result == True:
            p["exp"] += enemy_exp
            p["kills"] = p.get("kills", 0) + 1
            p["gold"] = p.get("gold", 0) + (boss_data[6] if is_boss and boss_data else enemy_level * 5)
            if is_boss and boss_data:
                loot = generate_boss_loot(boss_data)
                for item in loot:
                    if len(p.get("items", [])) < 12:
                        p.setdefault("items", []).append(item)
                if loot:
                    msg += f"🎒 Лут: {', '.join(loot)}\n"
            p["current_hp"] = stats["hp"]
            p["current_mp"] = stats["mp"]
            save_players(players)
            return {"response": msg.strip()}
        elif result == False:
            enemy_hp -= SPELLS[spell_name]["dmg"]
        elif result in ("healed", "shielded"):
            # Эффект применён, идём в бой
            pass
        else:
            return {"response": msg.strip()}

    # Цикл боя
    shield_active = (spell_name == "Щит из сена")
    turn = 0
    while stats["hp"] > 0 and enemy_hp > 0:
        turn += 1
        p_dodge = dodge_chance(stats["agi"], enemy_agi)
        e_dodge = dodge_chance(enemy_agi, stats["agi"])

        # Атака игрока
        if random.randint(1, 100) > p_dodge:
            dmg = max(3, stats["str"] + random.randint(-5, 10))
            enemy_hp -= dmg
            msg += f"⚔️ Ты бьёшь на {dmg}. HP врага: {max(0, enemy_hp)}\n"
        else:
            msg += "💨 Промах!\n"

        if enemy_hp <= 0:
            p["exp"] += enemy_exp
            p["kills"] = p.get("kills", 0) + 1
            p["gold"] = p.get("gold", 0) + (boss_data[6] if is_boss and boss_data else enemy_level * 5)
            if is_boss and boss_data:
                loot = generate_boss_loot(boss_data)
                for item in loot:
                    if len(p.get("items", [])) < 12:
                        p.setdefault("items", []).append(item)
                if loot:
                    msg += f"🎒 Лут: {', '.join(loot)}\n"
            p["level"] = get_level(p["exp"])
            p["current_hp"] = stats["hp"]
            p["current_mp"] = stats["mp"]
            msg += f"🏆 ПОБЕДА! +{enemy_exp} XP | Ур.{p['level']}"
            save_players(players)
            return {"response": msg.strip()}

        # Атака врага
        if random.randint(1, 100) > e_dodge:
            dmg_taken = max(2, enemy_str + random.randint(-5, 10))
            if shield_active:
                dmg_taken = int(dmg_taken * 0.7)
                shield_active = False
                msg += "🛡️ Щит поглотил 30% урона!\n"
            stats["hp"] -= dmg_taken
            msg += f"💥 Враг бьёт на {dmg_taken}. Твоё HP: {max(0, stats['hp'])}\n"
        else:
            msg += "💨 Враг промахнулся!\n"

    # Поражение
    p["losses"] = p.get("losses", 0) + 1
    lost = None
    if p.get("items") and not p.get("protect_loss"):
        lost = random.choice(p["items"])
        p["items"].remove(lost)
    p["protect_loss"] = False
    p["current_hp"] = stats["max_hp"]
    p["current_mp"] = stats["max_mp"]
    save_players(players)
    msg += f"💀 ПОРАЖЕНИЕ! Потерян предмет: {lost}" if lost else "💀 ПОРАЖЕНИЕ!"
    return {"response": msg.strip()}

# ──────────────────────────────────────────────
# 🌐 API
# ──────────────────────────────────────────────
@app.get("/adventure")
def adventure(user: str = Query(...), spell: str = Query(None)):
    players = load_players()
    if user not in players:
        players[user] = {
            "exp": 0, "level": 0, "items": list(STARTER_ITEMS),
            "consumables": dict(STARTER_CONSUMABLES),
            "current_hp": calc_hp(0), "current_mp": 0,
            "gold": 50, "kills": 0, "boss_kills": 0, "losses": 0,
            "power_boost": False, "protect_loss": False,
        }
    p = players[user]
    p["level"] = get_level(p["exp"])
    if "current_hp" not in p:
        p["current_hp"] = calc_hp(p["level"])
    if "current_mp" not in p:
        p["current_mp"] = calc_mp(p["level"])
    if "consumables" not in p:
        p["consumables"] = dict(STARTER_CONSUMABLES)

    boss = None
    roll = random.randint(1, 100)
    cum = 0
    for b in BOSSES:
        cum += b[3]
        if roll <= cum:
            boss = b
            break

    if boss:
        return do_battle(user, boss[0], boss[1], boss[4], boss[5], boss[6], boss[2], True, boss, spell)
    else:
        m = random.choice(MONSTERS)
        return do_battle(user, m[0], m[1], m[3], m[4], m[5], m[2], False, None, spell)

@app.get("/spells")
def list_spells(user: str = Query(...)):
    players = load_players()
    if user not in players:
        return {"response": "❌ Создай персонажа через !приключение"}
    level = get_level(players[user]["exp"])
    spells = get_available_spells(level)
    if not spells:
        return {"response": "🔮 Магия откроется с 3 уровня."}
    lines = ["🔮 Твои заклинания:"]
    for name, data in spells.items():
        lines.append(f"{name} (ур.{data['level']}, {data['mp_cost']} MP) — {data['desc']}")
    return {"response": " | ".join(lines)}

@app.get("/stats")
def stats(user: str = Query(...)):
    players = load_players()
    if user not in players:
        return {"response": "📋 Персонаж не создан. Напиши !приключение"}
    p = players[user]
    lvl = get_level(p["exp"])
    stats = get_player_stats(p.get("items", []), lvl)
    stats["hp"] = p.get("current_hp", stats["max_hp"])
    stats["mp"] = p.get("current_mp", stats["max_mp"])
    items = ", ".join(p.get("items", []))
    gold = p.get("gold", 0)
    msg = f"📊 {user} | Ур.{lvl} | XP: {p['exp']}/{exp_for_next_level(lvl)} | ❤️HP: {stats['hp']}/{stats['max_hp']} | 💧MP: {stats['mp']}/{stats['max_mp']} | ⚔️СИЛ: {stats['str']} | 💨ЛОВ: {stats['agi']} | 💰Золото: {gold} | 🎒: {items}"
    return {"response": msg}

@app.get("/top")
def top():
    players = load_players()
    sorted_players = sorted(players.items(), key=lambda x: x[1]["exp"], reverse=True)[:5]
    lines = ["🏆 ТОП-5 БЫЧАР:"]
    for i, (name, data) in enumerate(sorted_players, 1):
        lvl = get_level(data["exp"])
        lines.append(f"{i}. {name} — Ур.{lvl} ({data['exp']} XP)")
    return {"response": " | ".join(lines)}

@app.get("/monsters")
def list_monsters():
    lines = ["👹 БЕСТИАРИЙ:"]
    for m in MONSTERS:
        lines.append(f"{m[0]} (ур.{m[1]}, +{m[2]} XP)")
    lines.append("👑 БОССЫ:")
    for b in BOSSES:
        lines.append(f"{b[0]} (ур.{b[1]}, +{b[2]} XP, шанс {b[3]}%)")
    return {"response": " | ".join(lines)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))