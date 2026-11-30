import os
import sys
import json
import math
import random
import shutil
import traceback
import time
import copy
import datetime

# --- CONFIGURATION ---
os.environ["KIVY_NO_ARGS"] = "1"
from kivy.config import Config
Config.set('kivy', 'keyboard_mode', 'system')
Config.set('kivy', 'softinput_mode', 'pan') 
Config.set('kivy', 'exit_on_escape', '0')

try:
    from kivy.app import App
    from kivy.clock import Clock
    from kivy.core.window import Window
    from kivy.graphics import Color, Line, Rectangle, Ellipse
    from kivy.uix.screenmanager import ScreenManager, Screen
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.anchorlayout import AnchorLayout
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.button import Button
    from kivy.uix.label import Label
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.popup import Popup
    from kivy.uix.textinput import TextInput
    from kivy.uix.widget import Widget
    from kivy.metrics import dp
    from kivy.utils import platform
except ImportError:
    sys.exit("Kivy not found. Pip install kivy.")

# --- GLOBAL DATA STORE ---
MarioData = {}
DATA_FILE = "mario_training_data.json"
CORRUPT_FLAG = False
IO_ERROR_FLAG = False

# --- UNIT CONVERSION & BOUNDS CONSTANTS ---
KG_PER_LB = 0.45359237
LBS_PER_KG = 1.0 / KG_PER_LB
MAX_LIFT_LBS = 2200.0
MAX_LIFT_KG = 1000.0
MAX_BW_LBS = 1000.0
MAX_BW_KG = 450.0
MAX_REST_OVERTIME_SEC = 3600

# --- SETTINGS ---
BLUE = (0.2, 0.6, 1, 1)
RED = (1, 0.3, 0.3, 1)
GREEN = (0.2, 0.8, 0.2, 1)
GRAY = (0.3, 0.3, 0.3, 1)
CYAN = (0, 1, 1, 1)
YELLOW = (1, 1, 0, 1)
WHITE = (1, 1, 1, 1)

TEXT_SIZE = '18sp'
BTN_TEXT_SIZE = '16sp'
NOTE_SIZE = '16sp'

def get_top_padding():
    if platform == 'android':
        try:
            from jnius import autoclass
            Resources = autoclass('android.content.res.Resources')
            res = Resources.getSystem()
            res_id = res.getIdentifier('status_bar_height', 'dimen', 'android')
            if res_id > 0:
                return max(res.getDimensionPixelSize(res_id), dp(36)) + dp(10)
        except Exception:
            pass
        return dp(48)
    return dp(10)

def get_bottom_padding():
    if platform == 'android':
        try:
            from jnius import autoclass
            Resources = autoclass('android.content.res.Resources')
            res = Resources.getSystem()
            res_id = res.getIdentifier('navigation_bar_height', 'dimen', 'android')
            if res_id > 0:
                return max(res.getDimensionPixelSize(res_id), dp(24)) + dp(6)
        except Exception:
            pass
        return dp(28)
    return dp(10)

def get_screen_padding():
    return [dp(10), get_top_padding(), dp(10), get_bottom_padding()]

# --- FULL TEXTS ---
def get_info_text():
    protein_line = (
        "1.6g-2.2g of protein per kg of bodyweight"
        if is_kg()
        else "0.7g-1g of protein per lb of bodyweight"
    )
    return (
        "This 5-Week Fitness Plan is made to improve strength and muscle mass for the big 3 exercises "
        "(bench press, deadlift, and squat) by combining them along accessory exercises in an alternating pattern. "
        "It is inspired by the concepts of periodization, strength building, hypertrophy building, double progression, "
        "progressive overload, and the importance of rest and recovery.\n\n"
        "Cardio is optional but recommended.\n\n"
        "[b]THE SCIENCE BEHIND THE PLAN[/b]\n\n"
        "[b]PERIODIZATION & STRENGTH[/b]\n"
        "The plan uses Undulating Periodization. Rather than doing the same workout forever, the intensity waves up and down. "
        "The 'Big 3' prioritize Strength Building via high-intensity, low-rep sets (e.g., 3x3 @ 90%). "
        "This trains your Central Nervous System (CNS) to recruit more muscle fibers efficiently.\n\n"
        "[b]HYPERTROPHY & VOLUME[/b]\n"
        "Muscle size (Hypertrophy) requires volume and metabolic stress. The accessory exercises use 4x10 reps with short rest intervals "
        "to create 'the pump' (cellular swelling), signaling your body to repair and grow muscle tissue.\n\n"
        "[b]PROGRESSION METHODS[/b]\n"
        "Growth comes from Progressive Overload. For main lifts, weight increases linearly. "
        "For accessories, use Double Progression: keep the weight the same until you can hit 12 reps on the 4th set with good form on two consecutive exercise days. "
        "Only then do you increase the weight.\n\n"
        "[b]REST & RECOVERY[/b]\n"
        "You do not grow in the gym; you grow while you sleep. The plan includes a specific Deload (Week 5) to allow accumulated "
        "fatigue to dissipate, preventing burnout and injury while cementing your strength gains.\n\n"
        "[b]NUTRITION: FUELING THE MACHINE[/b]\n"
        f"[b]Protein:[/b] The building blocks. You need {protein_line} to maintain a positive nitrogen balance for repair.\n"
        "[b]Caloric Surplus:[/b] The energy. A slight caloric surplus puts your body in an anabolic (building) state "
        "and increases glycogen stores, giving you better leverage and strength.\n\n"
        "[b]CARDIO & HEART RATE ZONES[/b]\n"
        "Cardio improves recovery. Zones are calculated using the Karvonen (Heart Rate Reserve) formula:\n"
        "Max HR (MHR) = 220 - Age | Heart Rate Reserve (HRR) = MHR - Resting HR\n"
        "Target HR = (HRR x %) + Resting HR.\n"
        "[b]Zone 1 (50-60% HRR):[/b] Warm-up/Recovery.\n"
        "[b]Zone 2 (60-70% HRR):[/b] Endurance. The 'Conversational Pace'. Recommended for this plan (20 mins) to build aerobic base without fatigue.\n"
        "[b]Zone 3 (70-80% HRR):[/b] Moderate aerobic.\n"
        "[b]Zone 4 (80-90% HRR):[/b] Anaerobic threshold.\n"
        "[b]Zone 5 (90-100% HRR):[/b] Maximum effort."
    )

NOTE_MAIN = """[b]MAIN EXERCISE RULES[/b]\n\nThe percentage refers to the percentage of your 1 rep max (your "PR"), with your 1 rep max being 100%. This is automatically calculated."""
NOTE_PR = """[b]PR ATTEMPT RULES[/b]\n\nWarm up and rest a minimum of 5 minutes before attempting a PR. A PR is not valid if form is not correct. If a new PR is achieved, update the Big 3 weights data to reflect the new values."""
NOTE_ACC = """[b]ACCESSORY RULES[/b]\n\nOnce you can do 12 reps on your 4th set on two consecutive exercise days, increase max weight by the smallest increment possible and repeat. Update the accessory weights data to reflect the new values. Repeat the process in order to progressively overload."""
NOTE_DELOAD = """[b]DELOAD RULES[/b]\n\nThese must be easy and are meant to dissipate fatigue and allow for recovery. The percentage refers to the percentage of your 10 rep max."""
NOTE_ALL = """[b]GENERAL RULES[/b]\n\nIf you are unable to do all the reps consistently across all the sets, DO NOT REDUCE THE WEIGHT. Instead, reduce the rep count. Once comfortable, increase the rep count until you achieve the planned reps."""

CATS = {
    "UPPER BODY": {
        "Back": ["Back rows", "Face pulls", "Lat pulldowns", "Pull ups"],
        "Chest/Shoulders": ["Incline DB press", "Lateral raises", "Dips", "Shrugs"],
        "Arms": ["Tricep pushdowns", "Hammer curls", "Skull crushers", "Wrist curls"]
    },
    "LOWER BODY": {
        "Core/Inner": ["Abduction & adduction", "Calf raises", "Tib raises", "Ab crunches"],
        "Posterior Chain": ["RDLs", "Seated hamstring curl", "Hip thrust", "Farmer carry"],
        "Quads": ["Bulgarian split squats", "Leg press", "Leg extensions", "Step ups"]
    }
}

DEFAULT = {
    "Unit": "lbs",
    "Stats": {"Age": 27, "Height": "5'5", "Bodyweight": 155, "Resting HR": 60}, 
    "PRs": {"Bench Press": 240, "Deadlift": 315, "Squat": 225},
    "Accessory_Weights": {
        "Back rows": 135, "Face pulls": 40, "Lat pulldowns": 120, "Pull ups": 0,
        "Incline DB press": 65, "Lateral raises": 20, "Dips": 0, "Shrugs": 185,
        "Tricep pushdowns": 50, "Hammer curls": 30, "Skull crushers": 60, "Wrist curls": 30,
        "Abduction": 100, "Adduction": 100, "Calf raises": 100, "Tib raises": 25, "Ab crunches": 0,
        "RDLs": 185, "Seated hamstring curl": 90, "Hip thrust": 225, "Farmer carry": 100,
        "Bulgarian split squats": 40, "Leg press": 300, "Leg extensions": 110, "Step ups": 50
    },
    "Bodyweight_Log": [],
    "Notes": "",
    "Pip_Progress": {},
    "Timers": {"Cardio": {}},
    "Selections": {},
    "Swaps": {},
    "W5_Goals": {},
    "W5_Random": {}
}

ALL_EX = {"UPPER": [x for cat in CATS["UPPER BODY"].values() for x in cat], "LOWER": [x for cat in CATS["LOWER BODY"].values() for x in cat]}
BW_ACCESSORIES = {"Pull ups", "Dips", "Ab crunches"}

def get_data_file():
    if os.path.exists(DATA_FILE):
        return DATA_FILE
    app = App.get_running_app()
    if app and getattr(app, 'user_data_dir', None):
        try:
            os.makedirs(app.user_data_dir, exist_ok=True)
            return os.path.join(app.user_data_dir, DATA_FILE)
        except Exception:
            pass
    return DATA_FILE

def get_unit():
    return MarioData.get("Unit", "lbs")

def is_kg():
    return get_unit() == "kg"

def get_max_lift_display():
    return MAX_LIFT_KG if is_kg() else MAX_LIFT_LBS

def get_max_bw_display(unit=None):
    u = unit if unit is not None else get_unit()
    return MAX_BW_KG if u == "kg" else MAX_BW_LBS

def to_display_val(lbs_val):
    v = float(lbs_val)
    return v * KG_PER_LB if is_kg() else v

def from_display_val(display_val):
    v = float(display_val)
    return v * LBS_PER_KG if is_kg() else v

def fmt_w(w):
    val = round(float(w), 2)
    if val == int(val):
        return str(int(val))
    return f"{val:.2f}".rstrip('0').rstrip('.')

def fmt_w1(w):
    val = round(float(w), 1)
    if val == int(val):
        return str(int(val))
    return f"{val:.1f}"

def bw_entry_to_unit(entry, target_unit=None):
    if target_unit is None:
        target_unit = get_unit()
    val = float(entry["weight"])
    src_u = entry.get("unit", "lbs")
    if src_u == target_unit:
        return val
    if src_u == "lbs" and target_unit == "kg":
        return val * KG_PER_LB
    if src_u == "kg" and target_unit == "lbs":
        return val * LBS_PER_KG
    return val

def get_sorted_bw_entries():
    log = MarioData.get("Bodyweight_Log", [])
    parsed = []
    for idx, entry in enumerate(log):
        try:
            dt = datetime.date.fromisoformat(entry["date"])
            w_val = float(entry["weight"])
            if w_val > 0:
                parsed.append((idx, entry, dt))
        except (KeyError, TypeError, ValueError):
            continue
    parsed.sort(key=lambda item: (item[2], item[0]))
    return parsed

def sync_stats_bodyweight():
    entries = get_sorted_bw_entries()
    if entries:
        MarioData["Stats"]["Bodyweight"] = bw_entry_to_unit(entries[-1][1], "lbs")

def get_weekly_bw_averages(target_unit=None):
    if target_unit is None:
        target_unit = get_unit()
    entries = get_sorted_bw_entries()
    buckets = {}
    for _, entry, dt in entries:
        week_start = dt - datetime.timedelta(days=dt.weekday())
        buckets.setdefault(week_start, []).append(bw_entry_to_unit(entry, target_unit))
    weeks = []
    for ws in sorted(buckets.keys()):
        vals = buckets[ws]
        weeks.append({
            "week_start": ws,
            "week_end": ws + datetime.timedelta(days=6),
            "avg": sum(vals) / len(vals),
            "count": len(vals)
        })
    return weeks

def rnd(w): 
    return 5 * round(float(w) / 5)

def rnd_min(w, floor=5):
    return max(floor, rnd(w))

def rnd_display(w_display):
    step = 2.5 if is_kg() else 5.0
    return step * round(float(w_display) / step)

def rnd_plate_accessory(lbs_val, mode):
    val = to_display_val(lbs_val)
    if mode == "barbell":
        return rnd_display(val)
    if mode == "added":
        step = 1.25 if is_kg() else 2.5
        return step * round(val / step)
    return val

def calc_working_weight(lbs_base, pct=1.0):
    return rnd_display(to_display_val(float(lbs_base) * float(pct)))

def empty_bar_weight():
    return 20 if is_kg() else 45

def format_acc_label(n, wt, rp, det, pm, unit, is_deload=False):
    rp_display = rp.replace("10", "60s") if n == "Farmer carry" else rp
    if n in BW_ACCESSORIES and float(wt) <= 1e-6:
        clean_det = det.replace("(60%)", "").strip() if is_deload else det.strip()
        if clean_det and not clean_det.startswith("|"):
            clean_det = "| " + clean_det
        return f"{n}: {rp_display} @ Bodyweight {clean_det}".strip()
    parts = [f"{n}: {rp_display} @ {fmt_w(wt)} {unit}"]
    if det and det.strip():
        parts.append(det.strip())
    if pm and pm.strip():
        parts.append(pm.strip())
    return " ".join(parts)

def validate_w5_pr_input(lft, text, p):
    raw_txt = text.strip()
    if not raw_txt:
        p.show_error("Please enter a target weight.")
        return None
    try:
        val = float(raw_txt)
    except ValueError:
        p.show_error("Enter a valid number.")
        return None
    if val <= 0 or not math.isfinite(val):
        p.show_error("Weight must be greater than 0.")
        return None
    unit = get_unit()
    max_w = get_max_lift_display()
    if val > max_w:
        p.show_error(f"Weight cannot exceed {int(max_w)} {unit}.")
        return None
    snapped = max(2.5 if is_kg() else 5.0, rnd_display(val))
    cur_pr_disp = to_display_val(MarioData["PRs"].get(lft, 0))
    warnings = []
    if abs(val - snapped) > 1e-6:
        warnings.append(f"Rounds to {fmt_w(snapped)} {unit}.")
    if snapped <= cur_pr_disp + 1e-6:
        warnings.append(f"Not above PR ({fmt_w(cur_pr_disp)} {unit}).")
    if warnings and getattr(p, 'confirmed_val', None) != raw_txt:
        p.confirmed_val = raw_txt
        p.show_error(" ".join(warnings) + " Tap SAVE again.")
        return None
    return from_display_val(snapped)

def make_row_lbl(text, size_hint_x=0.7, font_size=TEXT_SIZE):
    l = Label(text=text, font_size=font_size, size_hint_x=size_hint_x, halign='left', valign='middle')
    l.bind(size=lambda inst, val: setattr(inst, 'text_size', (max(0, val[0] - dp(8)), val[1])))
    return l

def get_muscle_group_info(ex_name):
    search_name = "Abduction & adduction" if ex_name in ["Abduction", "Adduction"] else ex_name
    for part, groups in CATS.items():
        for mg, ex_list in groups.items():
            if search_name in ex_list:
                return part, mg, ex_list
    return None, None, []

def clear_global_rest(only_if_key=None, only_if_ctx=None):
    timers = MarioData.setdefault("Timers", {})
    if only_if_ctx is not None and timers.get("Global_Rest_Context") != only_if_ctx:
        return False
    if only_if_key is not None:
        keys = only_if_key if isinstance(only_if_key, (list, set, tuple)) else [only_if_key]
        if timers.get("Global_Rest_Key") not in keys:
            return False
    timers["Global_Rest"] = None
    timers["Global_Rest_Context"] = None
    timers["Global_Rest_Key"] = None
    return True

def get_active_rest_end(ctx):
    timers = MarioData.get("Timers", {})
    if timers.get("Global_Rest_Context") != ctx:
        return None
    end_time = timers.get("Global_Rest")
    if end_time is None:
        return None
    if time.time() - end_time > MAX_REST_OVERTIME_SEC:
        clear_global_rest(only_if_ctx=ctx)
        save_d()
        return None
    return end_time

def _safe_num(val):
    if isinstance(val, bool):
        return None
    try:
        num = float(val)
        return num if math.isfinite(num) else None
    except (TypeError, ValueError):
        return None

def load_d():
    global MarioData, CORRUPT_FLAG, IO_ERROR_FLAG
    CORRUPT_FLAG = False
    IO_ERROR_FLAG = False
    MarioData = copy.deepcopy(DEFAULT)
    data_path = get_data_file()
    if not os.path.exists(data_path): 
        return
    try:
        with open(data_path, 'r') as f:
            content = f.read().strip()
            if not content:
                return
            d = json.loads(content)
            if not isinstance(d, dict):
                CORRUPT_FLAG = True
                return

            if isinstance(d.get("Unit"), str) and d["Unit"] in ["lbs", "kg"]:
                MarioData["Unit"] = d["Unit"]

            if isinstance(d.get("Stats"), dict):
                st = d["Stats"]
                bw_v = _safe_num(st.get("Bodyweight"))
                if bw_v is not None and 0 < bw_v <= MAX_BW_LBS:
                    MarioData["Stats"]["Bodyweight"] = bw_v
                age_v = _safe_num(st.get("Age"))
                if age_v is not None and 10 <= int(age_v) <= 110:
                    MarioData["Stats"]["Age"] = int(age_v)
                rhr_v = _safe_num(st.get("Resting HR"))
                if rhr_v is not None and 30 <= int(rhr_v) <= 120:
                    MarioData["Stats"]["Resting HR"] = int(rhr_v)
                if isinstance(st.get("Height"), str):
                    MarioData["Stats"]["Height"] = st["Height"]

            if isinstance(d.get("PRs"), dict):
                prs = dict(d["PRs"])
                if "Bench" in prs and "Bench Press" not in prs:
                    prs["Bench Press"] = prs.pop("Bench")
                for k in ["Bench Press", "Deadlift", "Squat"]:
                    v = _safe_num(prs.get(k))
                    if v is not None and 0 < v <= MAX_LIFT_LBS:
                        MarioData["PRs"][k] = v

            old_acc = {}
            if isinstance(d.get("Accessory_Weights"), dict):
                acc_raw = dict(d["Accessory_Weights"])
                if "Abduction & adduction" in acc_raw:
                    val = acc_raw.pop("Abduction & adduction")
                    acc_raw.setdefault("Abduction", val)
                    acc_raw.setdefault("Adduction", val)
                for k, raw_v in acc_raw.items():
                    v = _safe_num(raw_v)
                    if isinstance(k, str) and v is not None and 0 <= v <= MAX_LIFT_LBS:
                        MarioData["Accessory_Weights"][k] = v
                        old_acc[k] = v

            if isinstance(d.get("Bodyweight_Log"), list):
                clean_bw = []
                for item in d["Bodyweight_Log"]:
                    if isinstance(item, dict):
                        d_str = item.get("date")
                        w_num = _safe_num(item.get("weight"))
                        u_str = item.get("unit")
                        if isinstance(d_str, str) and w_num is not None and u_str in ["lbs", "kg"]:
                            max_u = get_max_bw_display(u_str)
                            if 0 < w_num <= max_u:
                                try:
                                    datetime.date.fromisoformat(d_str)
                                    clean_bw.append({"date": d_str, "weight": w_num, "unit": u_str})
                                except ValueError:
                                    pass
                MarioData["Bodyweight_Log"] = clean_bw

            if isinstance(d.get("Notes"), str):
                MarioData["Notes"] = d["Notes"]

            if isinstance(d.get("Pip_Progress"), dict):
                clean_pips = {}
                for k, v in d["Pip_Progress"].items():
                    if isinstance(k, str) and isinstance(v, list):
                        clean_pips[k] = [bool(x) for x in v]
                MarioData["Pip_Progress"] = clean_pips

            timers_clean = {"Cardio": {}}
            if isinstance(d.get("Timers"), dict):
                t_raw = d["Timers"]
                gr = _safe_num(t_raw.get("Global_Rest"))
                if gr is not None:
                    timers_clean["Global_Rest"] = gr
                if isinstance(t_raw.get("Global_Rest_Context"), str):
                    timers_clean["Global_Rest_Context"] = t_raw["Global_Rest_Context"]
                if isinstance(t_raw.get("Global_Rest_Key"), str):
                    timers_clean["Global_Rest_Key"] = t_raw["Global_Rest_Key"]
                if isinstance(t_raw.get("Cardio"), dict):
                    for ck, cv in t_raw["Cardio"].items():
                        cv_num = _safe_num(cv)
                        if isinstance(ck, str) and cv_num is not None:
                            timers_clean["Cardio"][ck] = cv_num
                old_cd = _safe_num(t_raw.get("Work_Cardio"))
                old_ctx = t_raw.get("Work_Cardio_Context")
                if old_cd is not None and isinstance(old_ctx, str):
                    timers_clean["Cardio"].setdefault(old_ctx, old_cd)
            MarioData["Timers"] = timers_clean

            if isinstance(d.get("Selections"), dict):
                MarioData["Selections"] = {
                    k: [x for x in v if isinstance(x, str)]
                    for k, v in d["Selections"].items()
                    if isinstance(k, str) and isinstance(v, list)
                }

            if isinstance(d.get("Swaps"), dict):
                clean_swaps = {}
                for dk, dv in d["Swaps"].items():
                    if isinstance(dk, str) and isinstance(dv, dict):
                        clean_swaps[dk] = {
                            mg: ex for mg, ex in dv.items()
                            if isinstance(mg, str) and isinstance(ex, str)
                        }
                MarioData["Swaps"] = clean_swaps

            if isinstance(d.get("W5_Goals"), dict):
                clean_goals = {}
                for gk, gv in d["W5_Goals"].items():
                    gv_num = _safe_num(gv)
                    if isinstance(gk, str) and gv_num is not None and 0 < gv_num <= MAX_LIFT_LBS:
                        clean_goals[gk] = gv_num
                MarioData["W5_Goals"] = clean_goals

            if isinstance(d.get("W5_Random"), dict):
                MarioData["W5_Random"] = {
                    k: [x for x in v if isinstance(x, str)]
                    for k, v in d["W5_Random"].items()
                    if isinstance(k, str) and isinstance(v, list)
                }

            b = MarioData["PRs"].get("Bench Press", 0)
            dl = MarioData["PRs"].get("Deadlift", 0)
            s = MarioData["PRs"].get("Squat", 0)
            bw = MarioData["Stats"].get("Bodyweight", 0)

            if b > 0 or dl > 0 or s > 0:
                if "Shrugs" not in old_acc:
                    MarioData["Accessory_Weights"]["Shrugs"] = rnd_min(dl * 0.4 + bw * 0.2)
                if "Farmer carry" not in old_acc:
                    MarioData["Accessory_Weights"]["Farmer carry"] = rnd_min(dl * 0.3 + bw * 0.4)
                if "Wrist curls" not in old_acc:
                    MarioData["Accessory_Weights"]["Wrist curls"] = rnd_min(b * 0.15 + bw * 0.1)
                if "Step ups" not in old_acc:
                    MarioData["Accessory_Weights"]["Step ups"] = rnd_min(s * 0.2 + bw * 0.2)

    except (json.JSONDecodeError, ValueError):
        traceback.print_exc()
        CORRUPT_FLAG = True
    except Exception: 
        traceback.print_exc()
        IO_ERROR_FLAG = True

def save_d(): 
    try:
        data_path = get_data_file()
        temp_file = data_path + ".tmp"
        with open(temp_file, 'w') as f: 
            json.dump(MarioData, f, indent=4)
        os.replace(temp_file, data_path)
        return True
    except Exception: 
        traceback.print_exc()
        return False

def plt(w, is_barbell=True):
    try:
        w = float(w)
        if not math.isfinite(w) or w > (1500.0 if is_kg() else 3300.0):
            return ""
        if is_kg():
            base = 20.0 if is_barbell else 0.0
            plates = [20, 15, 10, 5, 2.5, 1.25]
        else:
            base = 45.0 if is_barbell else 0.0
            plates = [45, 35, 25, 10, 5, 2.5]
        if w < base - 1e-6: 
            return "Less than bar!" if is_barbell else "Just Bodyweight"
        s = (w - base) / 2.0 if is_barbell else w
        if s <= 1e-6: 
            return "Empty Bar" if is_barbell else "Bodyweight"
        l = []
        for p in plates:
            cnt = int((s + 1e-6) // p)
            if cnt > 0:
                l.extend([str(p)] * cnt)
                s -= cnt * p
        if not l:
            return "Empty Bar" if is_barbell else "Bodyweight"
        return f"[{', '.join(l)}] per side" if is_barbell else f"[{', '.join(l)}] added"
    except Exception: 
        return ""

def get_hr_target():
    try:
        age = int(MarioData["Stats"].get("Age", 27))
        rhr = int(MarioData["Stats"].get("Resting HR", 60))
        max_hr = max(rhr + 1, 220 - age)
        hrr = max(1, max_hr - rhr)
        return int((hrr * 0.60) + rhr)
    except Exception: 
        return 130 

def get_rot(w, d):
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    if d not in days: return ({}, "")
    td = (w - 1) * 5 + days.index(d)
    
    cat_map = [
        ("UPPER BODY", "Back"),
        ("UPPER BODY", "Chest/Shoulders"),
        ("UPPER BODY", "Arms"),
        ("LOWER BODY", "Quads"),
        ("LOWER BODY", "Posterior Chain"),
        ("LOWER BODY", "Core/Inner")
    ]
    
    acc = {}
    for i in range(4):
        c_idx = (td * 4 + i) % 6
        times_hit = sum(1 for prev in range(td) if c_idx in [(prev * 4 + j) % 6 for j in range(4)])
        ex_idx = times_hit % 4
        cat_main, cat_sub = cat_map[c_idx]
        ex_name = CATS[cat_main][cat_sub][ex_idx]
        acc[cat_sub] = ex_name
        
    return acc, "FULL BODY"

def get_day_accessories(w, d):
    acc, tp = get_rot(w, d)
    if not acc:
        return {}, tp
    swaps = MarioData.get("Swaps", {}).get(f"{w}_{d}", {})
    effective = dict(acc)
    for mg, new_ex in swaps.items():
        if mg in effective:
            effective[mg] = new_ex
    return effective, tp

def is_day_complete(w, d):
    if d in ["Saturday", "Sunday"]: 
        return True
        
    ml = {"Monday": "Deadlift", "Wednesday": "Bench Press", "Friday": "Squat"}.get(d)
    
    if w == 5:
        if d == "Wednesday": ml = "Deadlift"
        elif d == "Thursday": ml = "Bench Press"
        elif d == "Friday": ml = "Squat"
        else: ml = None
    
    required_keys = []
    if ml:
        required_keys.append((f"Warmup_{w}_{d}_{ml}", 4 if w == 5 else 3))
        if w != 5:
            required_keys.append((f"{w}_{d}_{ml}_Str", 3))
            required_keys.append((f"{w}_{d}_{ml}_Vol", 3))
        else:
            required_keys.append((f"{w}_{d}_{ml}_PR", 1))
    
    if w == 5:
        if d in ["Monday", "Tuesday"]:
            sel_key = f"{w}_{d}"
            selected = MarioData.get("Selections", {}).get(sel_key, [])
            if len(selected) != 4: 
                return False 
            for ex in selected: 
                if ex == "Abduction & adduction":
                    required_keys.append((f"{w}_{d}_Abduction", 3))
                    required_keys.append((f"{w}_{d}_Adduction", 3))
                else:
                    required_keys.append((f"{w}_{d}_{ex}", 3))
        else:
            rands = MarioData.get("W5_Random", {}).get(d, [])
            if len(rands) != 3: 
                return False 
            for ex in rands: 
                if ex == "Abduction & adduction":
                    required_keys.append((f"{w}_{d}_Abduction", 3))
                    required_keys.append((f"{w}_{d}_Adduction", 3))
                else:
                    required_keys.append((f"{w}_{d}_{ex}", 3))
    else:
        acc, tp = get_day_accessories(w, d)
        if acc:
            for ex in acc.values(): 
                if ex == "Abduction & adduction":
                    required_keys.append((f"{w}_{d}_Abduction", 4))
                    required_keys.append((f"{w}_{d}_Adduction", 4))
                else:
                    required_keys.append((f"{w}_{d}_{ex}", 4))
    
    if not required_keys:
        return False

    for k, req in required_keys:
        pips = MarioData["Pip_Progress"].get(k, [])
        if len(pips) < req or not all(pips[:req]): 
            return False
    return True


class PipButton(Button):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.background_color = GRAY
        self.color = WHITE
        self.bold = True
        self.is_done = False 

    def mark_done(self):
        self.is_done = True
        self.background_color = GREEN
        self.text = "DONE"

    def reset(self, txt):
        self.is_done = False
        self.background_color = GRAY
        self.text = txt


class LineGraph(Widget):
    def __init__(self, points=None, line_color=CYAN, unit="lbs", empty_text="No data logged yet.", **kw):
        super().__init__(**kw)
        self.points = points or []
        self.line_color = line_color
        self.unit = unit
        self.empty_text = empty_text
        self.bind(pos=self._redraw, size=self._redraw)

    def set_data(self, points, unit=None):
        self.points = points or []
        if unit is not None:
            self.unit = unit
        self._redraw()

    def _add_axis_lbl(self, text, x, y, w, h, halign='center', color=(0.8, 0.8, 0.85, 1), font_size='11sp', bold=False):
        lbl = Label(
            text=text,
            color=color,
            font_size=font_size,
            bold=bold,
            size_hint=(None, None),
            pos=(x, y),
            size=(w, h),
            halign=halign,
            valign='middle'
        )
        lbl.text_size = (w, h)
        self.add_widget(lbl)

    def _redraw(self, *args):
        if self.width < dp(60) or self.height < dp(60):
            return
        self.canvas.before.clear()
        self.clear_widgets()

        with self.canvas.before:
            Color(0.11, 0.12, 0.15, 1)
            Rectangle(pos=self.pos, size=self.size)
            Color(0.28, 0.30, 0.36, 1)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=1)

        if not self.points:
            self._add_axis_lbl(
                self.empty_text,
                self.x + dp(10),
                self.y,
                self.width - dp(20),
                self.height,
                halign='center',
                color=(0.65, 0.65, 0.7, 1),
                font_size='15sp'
            )
            return

        pad_left = dp(52)
        pad_right = dp(18)
        pad_bottom = dp(30)
        pad_top = dp(18)

        plot_x = self.x + pad_left
        plot_y = self.y + pad_bottom
        plot_w = max(dp(10), self.width - pad_left - pad_right)
        plot_h = max(dp(10), self.height - pad_top - pad_bottom)

        vals = [p[1] for p in self.points]
        min_v, max_v = min(vals), max(vals)
        span_v = max_v - min_v
        if span_v < 1.0:
            y_min = max(0.0, min_v - 2.0) if min_v >= 2.0 else 0.0
            y_max = max_v + 2.0
        else:
            pad_v = span_v * 0.15
            y_min = max(0.0, min_v - pad_v)
            y_max = max_v + pad_v
        y_range = max(0.1, y_max - y_min)

        date_counts = {}
        for dt, _, _ in self.points:
            o = dt.toordinal()
            date_counts[o] = date_counts.get(o, 0) + 1
        seen_counts = {}
        raw_x = []
        for dt, _, _ in self.points:
            o = dt.toordinal()
            idx_in_day = seen_counts.get(o, 0)
            seen_counts[o] = idx_in_day + 1
            cnt = date_counts[o]
            offset = (idx_in_day / float(cnt)) * 0.6 if cnt > 1 else 0.0
            raw_x.append(o + offset)

        min_x, max_x = min(raw_x), max(raw_x)
        x_span = max_x - min_x

        coords = []
        for xv, (_, val, _) in zip(raw_x, self.points):
            frac_x = 0.5 if x_span <= 1e-9 else (xv - min_x) / x_span
            frac_y = (val - y_min) / y_range
            px = plot_x + frac_x * plot_w
            py = plot_y + frac_y * plot_h
            coords.append((px, py))

        with self.canvas.before:
            for i in range(4):
                frac = i / 3.0
                gy = plot_y + frac * plot_h
                Color(0.22, 0.24, 0.29, 1)
                Line(points=[plot_x, gy, plot_x + plot_w, gy], width=1)

            Color(0.45, 0.48, 0.55, 1)
            Line(points=[plot_x, plot_y, plot_x, plot_y + plot_h], width=1.1)
            Line(points=[plot_x, plot_y, plot_x + plot_w, plot_y], width=1.1)

            if len(coords) >= 2:
                flat = []
                for px, py in coords:
                    flat.extend([px, py])
                Color(*self.line_color)
                Line(points=flat, width=dp(2))

            r = dp(4)
            Color(*self.line_color)
            for px, py in coords:
                Ellipse(pos=(px - r, py - r), size=(r * 2, r * 2))

        for i in range(4):
            frac = i / 3.0
            gy = plot_y + frac * plot_h
            tick_val = y_min + frac * y_range
            self._add_axis_lbl(
                fmt_w1(tick_val),
                self.x + dp(2),
                gy - dp(10),
                pad_left - dp(6),
                dp(20),
                halign='right'
            )

        if len(coords) == 1:
            px, py = coords[0]
            self._add_axis_lbl(
                f"{fmt_w1(self.points[0][1])} {self.unit}",
                px - dp(45),
                py + dp(8),
                dp(90),
                dp(18),
                halign='center',
                color=WHITE,
                font_size='12sp',
                bold=True
            )

        lbl_w = dp(64)
        lbl_h = dp(22)
        lbl_y = self.y + dp(4)
        if len(self.points) == 1:
            self._add_axis_lbl(self.points[0][2], coords[0][0] - lbl_w / 2, lbl_y, lbl_w, lbl_h, halign='center')
        elif len(self.points) == 2:
            self._add_axis_lbl(self.points[0][2], plot_x, lbl_y, lbl_w, lbl_h, halign='left')
            self._add_axis_lbl(self.points[-1][2], plot_x + plot_w - lbl_w, lbl_y, lbl_w, lbl_h, halign='right')
        else:
            self._add_axis_lbl(self.points[0][2], plot_x, lbl_y, lbl_w, lbl_h, halign='left')
            if x_span >= 2.0 and plot_w >= lbl_w * 3.1:
                mid_ord = int(round((min_x + max_x) / 2.0))
                mid_lbl = datetime.date.fromordinal(mid_ord).strftime("%m/%d")
                mid_x = plot_x + (plot_w - lbl_w) / 2.0
                self._add_axis_lbl(mid_lbl, mid_x, lbl_y, lbl_w, lbl_h, halign='center')
            self._add_axis_lbl(self.points[-1][2], plot_x + plot_w - lbl_w, lbl_y, lbl_w, lbl_h, halign='right')


class BodyweightEntryPopup(Popup):
    def __init__(self, title_text, save_callback, initial_weight="", initial_unit=None, initial_date=None, **kw):
        super().__init__(**kw)
        self.title = title_text.upper()
        self.size_hint = (0.9, None)
        self.height = dp(460)
        self.save_callback = save_callback
        self.selected_unit = initial_unit if initial_unit in ["lbs", "kg"] else get_unit()
        date_default = initial_date if initial_date else datetime.date.today().isoformat()

        layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))

        lbl_w = Label(text="Weight:", size_hint_y=None, height=dp(24), halign='left', valign='middle')
        lbl_w.bind(size=lbl_w.setter('text_size'))
        layout.add_widget(lbl_w)
        self.input_w = TextInput(
            text=str(initial_weight),
            multiline=False,
            input_type='number',
            input_filter='float',
            hint_text="e.g. 155.5",
            size_hint_y=None,
            height=dp(46),
            font_size='20sp'
        )
        layout.add_widget(self.input_w)

        unit_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
        self.btn_lbs = Button(text="LBS", font_size=BTN_TEXT_SIZE)
        self.btn_kg = Button(text="KG", font_size=BTN_TEXT_SIZE)
        self.btn_lbs.bind(on_release=lambda x: self.set_unit("lbs"))
        self.btn_kg.bind(on_release=lambda x: self.set_unit("kg"))
        unit_row.add_widget(self.btn_lbs)
        unit_row.add_widget(self.btn_kg)
        layout.add_widget(unit_row)
        self._refresh_unit_btns()

        lbl_d = Label(text="Date (YYYY-MM-DD):", size_hint_y=None, height=dp(24), halign='left', valign='middle')
        lbl_d.bind(size=lbl_d.setter('text_size'))
        layout.add_widget(lbl_d)
        self.input_d = TextInput(
            text=date_default,
            multiline=False,
            hint_text="YYYY-MM-DD",
            size_hint_y=None,
            height=dp(44),
            font_size='18sp'
        )
        layout.add_widget(self.input_d)

        date_btns = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        date_btns.add_widget(Button(text="-1 Day", font_size='14sp', on_release=lambda x: self.shift_date(-1)))
        date_btns.add_widget(Button(text="Today", font_size='14sp', on_release=lambda x: self.set_today()))
        date_btns.add_widget(Button(text="+1 Day", font_size='14sp', on_release=lambda x: self.shift_date(1)))
        layout.add_widget(date_btns)

        self.err_lbl = Label(text="", color=RED, font_size='13sp', size_hint_y=None, height=dp(30), halign='center', valign='middle')
        self.err_lbl.bind(size=self.err_lbl.setter('text_size'))
        layout.add_widget(self.err_lbl)

        btn_row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
        btn_row.add_widget(Button(text="SAVE", background_color=GREEN, font_size='18sp', on_release=self._on_save))
        btn_row.add_widget(Button(text="CANCEL", background_color=GRAY, font_size='18sp', on_release=self.dismiss))
        layout.add_widget(btn_row)

        self.content = layout
        if not initial_weight:
            Clock.schedule_once(lambda dt: setattr(self.input_w, 'focus', True), 0.2)

    def _refresh_unit_btns(self):
        self.btn_lbs.background_color = BLUE if self.selected_unit == "lbs" else GRAY
        self.btn_kg.background_color = BLUE if self.selected_unit == "kg" else GRAY

    def set_unit(self, unit):
        self.selected_unit = unit
        self._refresh_unit_btns()

    def set_today(self):
        self.input_d.text = datetime.date.today().isoformat()
        self.err_lbl.text = ""

    def shift_date(self, delta_days):
        today = datetime.date.today()
        try:
            dt = datetime.date.fromisoformat(self.input_d.text.strip())
        except ValueError:
            dt = today
        new_dt = dt + datetime.timedelta(days=delta_days)
        if new_dt > today:
            new_dt = today
            self.err_lbl.text = "Date cannot be in the future."
        else:
            self.err_lbl.text = ""
        self.input_d.text = new_dt.isoformat()

    def _on_save(self, instance):
        w_txt = self.input_w.text.strip()
        d_txt = self.input_d.text.strip()
        if not w_txt:
            self.err_lbl.text = "Please enter a bodyweight."
            return
        try:
            w_val = float(w_txt)
        except ValueError:
            self.err_lbl.text = "Enter a valid number for weight."
            return
        if w_val <= 0 or not math.isfinite(w_val):
            self.err_lbl.text = "Weight must be greater than 0."
            return
        max_bw = get_max_bw_display(self.selected_unit)
        if w_val > max_bw:
            self.err_lbl.text = f"Weight cannot exceed {int(max_bw)} {self.selected_unit}."
            return
        try:
            dt = datetime.date.fromisoformat(d_txt)
        except ValueError:
            self.err_lbl.text = "Date must be in YYYY-MM-DD format."
            return
        if dt > datetime.date.today():
            self.err_lbl.text = "Date cannot be in the future."
            return
        self.save_callback(w_val, self.selected_unit, dt.isoformat(), self)


class UpdatePopup(Popup):
    def __init__(self, title_text, save_callback, input_filter='float', hint_text='', initial_text='', **kw):
        super().__init__(**kw)
        self.title = title_text.upper()
        self.size_hint = (0.85, None)
        self.height = dp(265) 
        self.confirmed_val = None
        
        layout = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        self.input = TextInput(
            text=str(initial_text),
            multiline=False,
            input_type='number',
            input_filter=input_filter,
            hint_text=hint_text,
            size_hint_y=None,
            height=dp(50),
            font_size='22sp'
        )
        layout.add_widget(self.input)
        
        self.err_lbl = Label(text="", color=RED, font_size='13sp', size_hint_y=None, height=dp(42), halign='center', valign='middle')
        self.err_lbl.bind(size=self.err_lbl.setter('text_size'))
        layout.add_widget(self.err_lbl)
        
        btn_row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        save_btn = Button(text="SAVE", background_color=GREEN, font_size='18sp')
        save_btn.bind(on_release=lambda x: save_callback(self.input.text, self))
        btn_row.add_widget(save_btn)
        cancel_btn = Button(text="CANCEL", background_color=GRAY, font_size='18sp', on_release=self.dismiss)
        btn_row.add_widget(cancel_btn)
        layout.add_widget(btn_row)
        
        self.content = layout
        Clock.schedule_once(self._focus_input, 0.2)
        
    def _focus_input(self, dt):
        self.input.focus = True

    def show_error(self, msg):
        self.err_lbl.text = msg


class BaseScreen(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.main_layout = BoxLayout(orientation='vertical', padding=get_screen_padding(), spacing=dp(10))
        self.content_area = BoxLayout(orientation='vertical', spacing=dp(10))
        self.main_layout.add_widget(self.content_area)
        
        self.nav_bar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        self.back_btn = Button(text="Back", font_size=BTN_TEXT_SIZE, background_color=BLUE)
        self.back_btn.bind(on_release=self.go_back)
        self.nav_bar.add_widget(self.back_btn)
        
        self.main_layout.add_widget(self.nav_bar)
        self.add_widget(self.main_layout)

    def go_back(self, i=None): 
        self.manager.current = getattr(self, 'back_target', 'menu')


class BaseScroll(Screen): 
    def __init__(self, **kw):
        super().__init__(**kw)
        self.main_layout = BoxLayout(orientation='vertical', padding=get_screen_padding(), spacing=dp(10))
        
        self.scroll = ScrollView(size_hint=(1, 1))
        self.content = GridLayout(cols=1, spacing=dp(10), size_hint_y=None, padding=[0, dp(10), 0, dp(10)])
        self.content.bind(minimum_height=self.content.setter('height'))
        self.scroll.add_widget(self.content)
        self.main_layout.add_widget(self.scroll)
        
        self.nav_bar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        self.back_btn = Button(text="Back", font_size=BTN_TEXT_SIZE, background_color=BLUE)
        self.back_btn.bind(on_release=self.go_back)
        self.nav_bar.add_widget(self.back_btn)
        
        self.main_layout.add_widget(self.nav_bar)
        self.add_widget(self.main_layout)

    def go_back(self, i=None): 
        self.manager.current = getattr(self, 'back_target', 'menu')

    def on_enter(self): 
        self.scroll.scroll_y = 1

    def add_lbl(self, t, sz=TEXT_SIZE, b=False, c=WHITE):
        l = Label(text=t, font_size=sz, bold=b, color=c, size_hint_y=None, halign='center', valign='middle')
        l.bind(width=lambda *x: l.setter('text_size')(l, (l.width, None)))
        l.bind(texture_size=lambda *x: l.setter('height')(l, l.texture_size[1]))
        self.content.add_widget(l)


class Menu(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        
        self.main_layout = BoxLayout(orientation='vertical', padding=get_screen_padding(), spacing=dp(10))
        
        self.scroll = ScrollView(size_hint=(1, 1))
        self.top_box = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None)
        self.top_box.bind(minimum_height=self.top_box.setter('height'))
        
        self.top_box.add_widget(Label(text="GOOPY'S 5-WEEK PROGRAM", font_size='24sp', bold=True, size_hint_y=None, height=dp(60)))
        
        for t, s in [
            ("Custom Workout", 'custom_sel'),
            ("View Exercises of the Day", 'day'), 
            ("View Summary of Full 5-Week Plan", 'plan'), 
            ("Update Weights", 'u_menu'),
            ("Bodyweight Monitor", 'bw_monitor')
        ]:
            b = Button(text=t, font_size='18sp', size_hint_y=None, height=dp(60))
            b.bind(on_release=lambda x, screen_name=s: setattr(self.manager, 'current', screen_name))
            self.top_box.add_widget(b)
            
        b_notes = Button(text="Personal Notes", font_size='18sp', size_hint_y=None, height=dp(60))
        b_notes.bind(on_release=self.go_notes)
        self.top_box.add_widget(b_notes)
        
        self.scroll.add_widget(self.top_box)
        self.main_layout.add_widget(self.scroll)
        
        self.bottom_box = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None, height=dp(200))
        
        b_info = Button(text="INFORMATION", font_size='18sp', size_hint_y=None, height=dp(60))
        b_info.bind(on_release=self.show_info)
        self.bottom_box.add_widget(b_info)
        
        btn_rst = Button(text="RESET ALL SETS", font_size='18sp', size_hint_y=None, height=dp(60), background_color=BLUE)
        btn_rst.bind(on_release=self.init_pip_reset)
        self.bottom_box.add_widget(btn_rst)
        
        btn_new = Button(text="NEW USER", font_size='18sp', size_hint_y=None, height=dp(60), background_color=RED)
        btn_new.bind(on_release=self.confirm_reset)
        self.bottom_box.add_widget(btn_new)
        
        self.main_layout.add_widget(self.bottom_box)
        self.add_widget(self.main_layout)
        
    def show_info(self, i):
        p = Popup(title="INFORMATION", size_hint=(0.9, 0.8))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        sl = ScrollView()
        lb = Label(text=get_info_text(), markup=True, size_hint_y=None, halign='left', valign='top')
        lb.bind(width=lambda*x: lb.setter('text_size')(lb, (lb.width, None)))
        lb.bind(texture_size=lambda*x: lb.setter('height')(lb, lb.texture_size[1]))
        sl.add_widget(lb)
        c.add_widget(sl)
        
        c.add_widget(Button(text="CLOSE", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=p.dismiss))
        p.content = c
        p.open()

    def go_notes(self, instance): 
        setattr(self.manager.get_screen('notes'), 'back_target', 'menu')
        self.manager.current = 'notes'

    def init_pip_reset(self, i): 
        self.confirm_dialog(
            "RESET ALL SETS", 
            "You are about to reset all set progress. This will begin a new cycle. Do you want to reset all set progress and begin a new cycle?\n\nThis will NOT delete your weight data.", 
            self.do_pip_reset
        )

    def do_pip_reset(self, p):
        MarioData["Pip_Progress"] = {}
        MarioData["Timers"] = {"Cardio": {}}
        MarioData["W5_Goals"] = {}
        MarioData["W5_Random"] = {}
        MarioData["Selections"] = {}
        MarioData["Swaps"] = {}
        save_d()
        p.dismiss()
        self.manager.get_screen('day').refresh_buttons()
        if self.manager.current in ('work', 'warm'):
            self.manager.current = 'menu'

    def confirm_reset(self, i): 
        self.confirm_dialog("NEW USER", "WARNING:\nDelete all saved data?", self.do_reset, is_warning=True)

    def do_reset(self, p): 
        p.dismiss()
        self.manager.current = 'new'

    def confirm_dialog(self, title, text, yes_action, is_warning=False):
        p = Popup(title=title, size_hint=(0.9, 0.6))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        txt_color = RED if is_warning else WHITE
        l = Label(text=text, halign='center', valign='middle', font_size='20sp', color=txt_color)
        l.bind(size=l.setter('text_size'))
        c.add_widget(l)
        
        b = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        b.add_widget(Button(text="YES", font_size=BTN_TEXT_SIZE, background_color=RED, on_release=lambda x: yes_action(p)))
        b.add_widget(Button(text="NO", font_size=BTN_TEXT_SIZE, on_release=p.dismiss))
        c.add_widget(b)
        
        p.content = c
        p.open()


class BodyweightMonitor(BaseScroll):
    def __init__(self, **kw):
        self.back_target = 'menu'
        super().__init__(**kw)

    def on_enter(self):
        super().on_enter()
        self.render_monitor()

    def toggle_display_unit(self, instance):
        MarioData["Unit"] = "kg" if get_unit() == "lbs" else "lbs"
        save_d()
        self.render_monitor()

    def open_add_popup(self, instance):
        BodyweightEntryPopup("Log Bodyweight", self._save_new_entry).open()

    def _save_new_entry(self, weight, unit, date_str, popup):
        MarioData.setdefault("Bodyweight_Log", []).append({
            "date": date_str,
            "weight": weight,
            "unit": unit
        })
        sync_stats_bodyweight()
        save_d()
        popup.dismiss()
        self.render_monitor()

    def open_edit_popup(self, raw_idx):
        log = MarioData.get("Bodyweight_Log", [])
        if raw_idx < 0 or raw_idx >= len(log):
            return
        entry = log[raw_idx]
        BodyweightEntryPopup(
            "Edit Bodyweight",
            lambda w, u, d, pop, idx=raw_idx: self._save_edited_entry(idx, w, u, d, pop),
            initial_weight=fmt_w(entry["weight"]),
            initial_unit=entry.get("unit", "lbs"),
            initial_date=entry.get("date", datetime.date.today().isoformat())
        ).open()

    def _save_edited_entry(self, raw_idx, weight, unit, date_str, popup):
        log = MarioData.setdefault("Bodyweight_Log", [])
        if 0 <= raw_idx < len(log):
            log[raw_idx] = {"date": date_str, "weight": weight, "unit": unit}
            sync_stats_bodyweight()
            save_d()
        popup.dismiss()
        self.render_monitor()

    def confirm_delete(self, raw_idx):
        log = MarioData.get("Bodyweight_Log", [])
        if raw_idx < 0 or raw_idx >= len(log):
            return
        entry = log[raw_idx]
        p = Popup(title="DELETE ENTRY", size_hint=(0.9, 0.45))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        l = Label(
            text=f"Delete entry from {entry['date']} ({fmt_w(entry['weight'])} {entry['unit']})?",
            halign='center',
            valign='middle',
            font_size='18sp',
            color=WHITE
        )
        l.bind(size=l.setter('text_size'))
        c.add_widget(l)
        b = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        b.add_widget(Button(text="YES", font_size=BTN_TEXT_SIZE, background_color=RED, on_release=lambda x: self._do_delete(raw_idx, p)))
        b.add_widget(Button(text="NO", font_size=BTN_TEXT_SIZE, on_release=p.dismiss))
        c.add_widget(b)
        p.content = c
        p.open()

    def _do_delete(self, raw_idx, popup):
        log = MarioData.get("Bodyweight_Log", [])
        if 0 <= raw_idx < len(log):
            log.pop(raw_idx)
            sync_stats_bodyweight()
            save_d()
        popup.dismiss()
        self.render_monitor()

    def render_monitor(self):
        self.content.clear_widgets()
        unit = get_unit()
        entries = get_sorted_bw_entries()
        weeks = get_weekly_bw_averages(unit)

        self.add_lbl("BODYWEIGHT MONITOR", '24sp', True, WHITE)

        top_row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(10))
        btn_add = Button(text="+ LOG BODYWEIGHT", font_size=BTN_TEXT_SIZE, background_color=GREEN, size_hint_x=0.62)
        btn_add.bind(on_release=self.open_add_popup)
        top_row.add_widget(btn_add)

        btn_unit = Button(text=f"UNIT: {unit.upper()}", font_size=BTN_TEXT_SIZE, background_color=BLUE, size_hint_x=0.38)
        btn_unit.bind(on_release=self.toggle_display_unit)
        top_row.add_widget(btn_unit)
        self.content.add_widget(top_row)

        today = datetime.date.today()
        cur_week_start = today - datetime.timedelta(days=today.weekday())
        cur_week_info = next((wk for wk in weeks if wk["week_start"] == cur_week_start), None)

        if entries:
            latest_val = bw_entry_to_unit(entries[-1][1], unit)
            first_val = bw_entry_to_unit(entries[0][1], unit)
            diff = latest_val - first_val
            sign = "+" if diff > 1e-6 else ""
            summary_lines = [f"Latest: {fmt_w1(latest_val)} {unit} ({entries[-1][1]['date']}) | Change: {sign}{fmt_w1(diff)} {unit}"]
            if cur_week_info:
                ws, we = cur_week_info["week_start"], cur_week_info["week_end"]
                cnt_txt = "1 log" if cur_week_info['count'] == 1 else f"{cur_week_info['count']} logs"
                summary_lines.append(
                    f"This Week Avg ({ws.strftime('%b %d')}-{we.strftime('%b %d')}): {fmt_w1(cur_week_info['avg'])} {unit} ({cnt_txt})"
                )
            elif weeks:
                lw = weeks[-1]
                ws, we = lw["week_start"], lw["week_end"]
                cnt_txt = "1 log" if lw['count'] == 1 else f"{lw['count']} logs"
                summary_lines.append(
                    f"Latest Week Avg ({ws.strftime('%b %d')}-{we.strftime('%b %d')}): {fmt_w1(lw['avg'])} {unit} ({cnt_txt})"
                )
            self.add_lbl("\n".join(summary_lines), '15sp', True, YELLOW)
        else:
            self.add_lbl("Log your bodyweight to track daily trends and Mon-Sun weekly averages.", '15sp', False, (0.8, 0.8, 0.8, 1))

        self.add_lbl(f"BODYWEIGHT OVER TIME ({unit.upper()})", '17sp', True, CYAN)
        daily_pts = [(dt, bw_entry_to_unit(entry, unit), dt.strftime("%m/%d")) for _, entry, dt in entries]
        daily_graph = LineGraph(
            points=daily_pts,
            line_color=CYAN,
            unit=unit,
            empty_text="No bodyweight entries yet.",
            size_hint_y=None,
            height=dp(215)
        )
        self.content.add_widget(daily_graph)

        self.add_lbl(f"WEEKLY AVERAGE OVER TIME (MON-SUN, {unit.upper()})", '17sp', True, GREEN)
        weekly_pts = [(wk["week_start"], wk["avg"], wk["week_start"].strftime("%m/%d")) for wk in weeks]
        weekly_graph = LineGraph(
            points=weekly_pts,
            line_color=GREEN,
            unit=unit,
            empty_text="No weekly averages yet.",
            size_hint_y=None,
            height=dp(215)
        )
        self.content.add_widget(weekly_graph)

        if weeks:
            self.add_lbl("WEEKLY AVERAGES (MON-SUN)", '17sp', True, CYAN)
            for wk in reversed(weeks):
                ws, we = wk["week_start"], wk["week_end"]
                cnt_txt = "1 log" if wk["count"] == 1 else f"{wk['count']} logs"
                range_str = f"{ws.strftime('%b %d')} - {we.strftime('%b %d, %Y')}"
                self.add_lbl(f"{range_str}: {fmt_w1(wk['avg'])} {unit} ({cnt_txt})", '15sp', False, WHITE)

        self.add_lbl("BODYWEIGHT HISTORY", '17sp', True, CYAN)
        if not entries:
            self.add_lbl("No entries recorded yet.", '15sp', False, (0.7, 0.7, 0.7, 1))
        else:
            for raw_idx, entry, dt in reversed(entries):
                row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(6))
                src_u = entry.get("unit", "lbs")
                orig_txt = f"{fmt_w(entry['weight'])} {src_u}"
                if src_u != unit:
                    conv_val = bw_entry_to_unit(entry, unit)
                    display_txt = f"{entry['date']}: {orig_txt} ({fmt_w1(conv_val)} {unit})"
                else:
                    display_txt = f"{entry['date']}: {orig_txt}"

                row.add_widget(make_row_lbl(display_txt, size_hint_x=0.62, font_size='15sp'))

                btn_edit = Button(text="Edit", size_hint_x=0.19, font_size='15sp')
                btn_edit.bind(on_release=lambda x, idx=raw_idx: self.open_edit_popup(idx))
                row.add_widget(btn_edit)

                btn_del = Button(text="Del", size_hint_x=0.19, font_size='15sp', background_color=RED)
                btn_del.bind(on_release=lambda x, idx=raw_idx: self.confirm_delete(idx))
                row.add_widget(btn_del)

                self.content.add_widget(row)


class UpdateWeightsMenu(BaseScreen):
    def __init__(self, **kw):
        self.back_target = 'menu'
        super().__init__(**kw)
        self.content_area.add_widget(Label(text="UPDATE WEIGHTS", font_size='22sp', bold=True, size_hint_y=None, height=dp(60)))
        self.unit_lbl = Label(text="Current Units: LBS", font_size='18sp', bold=True, color=CYAN, size_hint_y=None, height=dp(35))
        self.content_area.add_widget(self.unit_lbl)

        box = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None)
        box.bind(minimum_height=box.setter('height'))

        b_pr = Button(text="Update Big 3 Weights", font_size='18sp', size_hint_y=None, height=dp(60))
        b_pr.bind(on_release=lambda x: setattr(self.manager, 'current', 'u_pr'))
        box.add_widget(b_pr)

        b_acc = Button(text="Update Accessory Weights", font_size='18sp', size_hint_y=None, height=dp(60))
        b_acc.bind(on_release=lambda x: setattr(self.manager, 'current', 'u_cat'))
        box.add_widget(b_acc)

        b_unit = Button(text="Change Units KG/LBS", font_size='18sp', size_hint_y=None, height=dp(60), background_color=BLUE)
        b_unit.bind(on_release=self.toggle_units)
        box.add_widget(b_unit)

        anc = AnchorLayout(anchor_y='top')
        anc.add_widget(box)
        self.content_area.add_widget(anc)

    def on_enter(self):
        self.unit_lbl.text = f"Current Units: {get_unit().upper()}"

    def toggle_units(self, instance):
        MarioData["Unit"] = "kg" if get_unit() == "lbs" else "lbs"
        save_d()
        self.unit_lbl.text = f"Current Units: {get_unit().upper()}"


class DaySel(BaseScreen):
    def __init__(self, **kw): 
        super().__init__(**kw)
        self.active_week = None
        self.show_w()

    def on_enter(self):
        self.refresh_buttons()

    def go_back(self, i=None):
        if self.active_week:
            self.show_w()
        else:
            super().go_back(i)

    def show_w(self, i=None):
        self.active_week = None 
        self.content_area.clear_widgets()
        
        scroll = ScrollView(size_hint=(1, 1))
        box = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None, padding=dp(10))
        box.bind(minimum_height=box.setter('height'))
        
        box.add_widget(Label(text="SELECT WEEK", font_size='20sp', bold=True, size_hint_y=None, height=dp(60)))
        
        for idx in range(1, 6):
            btn_color = GREEN if self.is_week_complete(idx) else GRAY
            b = Button(text=f"WEEK {idx}", font_size='18sp', size_hint_y=None, height=dp(60), background_color=btn_color)
            b.bind(on_release=lambda x, w=idx: self.show_d(w))
            box.add_widget(b)
            
        scroll.add_widget(box)
        self.content_area.add_widget(scroll)
        
    def show_d(self, w):
        self.active_week = w
        self.content_area.clear_widgets()
        
        scroll = ScrollView(size_hint=(1, 1))
        box = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None, padding=dp(10))
        box.bind(minimum_height=box.setter('height'))
        
        box.add_widget(Label(text=f"WEEK {w}", font_size='20sp', bold=True, size_hint_y=None, height=dp(60)))
        
        for d in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]:
            btn_color = GREEN if is_day_complete(w, d) else GRAY
            b = Button(text=d, font_size='18sp', size_hint_y=None, height=dp(60), background_color=btn_color)
            b.bind(on_release=lambda x, day=d: self.handle_day_click(w, day))
            box.add_widget(b)
            
        scroll.add_widget(box)
        self.content_area.add_widget(scroll)
        
    def is_week_complete(self, w):
        return all(is_day_complete(w, d) for d in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])

    def handle_day_click(self, w, d):
        if w == 5 and d in ["Wednesday", "Thursday", "Friday"]: 
            lift_name = 'Squat' if d == 'Friday' else 'Bench Press' if d == 'Thursday' else 'Deadlift'
            if lift_name in MarioData.get("W5_Goals", {}):
                self.load_work(w, d)
            else:
                suggested = calc_working_weight(MarioData["PRs"].get(lift_name, 0), 1.05)
                UpdatePopup(
                    f"{lift_name} PR WEIGHT ({get_unit().upper()})",
                    lambda val, pop, lft=lift_name: self.save_w5_goal(w, d, lft, val, pop),
                    hint_text=f"e.g. {fmt_w(suggested)} {get_unit()}"
                ).open()
        else: 
            self.load_work(w, d)

    def save_w5_goal(self, w, d, lft, text, p):
        goal_lbs = validate_w5_pr_input(lft, text, p)
        if goal_lbs is None:
            return
        MarioData.setdefault("W5_Goals", {})[lft] = goal_lbs
        save_d()
        p.dismiss()
        self.load_work(w, d)

    def load_work(self, w, d):
        ws = App.get_running_app().root.get_screen('work')
        ws.curr_w = w
        ws.curr_d = d
        ws.sel = []
        ws.w5_selection_done = False
        ws.scroll.scroll_y = 1
        if self.manager.current == 'work':
            ws.render(w, d)
        else:
            self.manager.current = 'work'

    def refresh_buttons(self): 
        if self.active_week:
            self.show_d(self.active_week)
        else:
            self.show_w() 


class FullPlan(BaseScroll):
    def on_enter(self):
        super().on_enter()
        self.content.clear_widgets() 
        self.content.spacing = dp(0) 
        
        for w in range(1, 6):
            l_w = Label(text=f"WEEK {w}", font_size='20sp', bold=True, color=CYAN, size_hint_y=None, halign='center', valign='middle')
            l_w.bind(width=lambda *x, l=l_w: l.setter('text_size')(l, (l.width, None)))
            l_w.bind(texture_size=lambda *x, l=l_w: l.setter('height')(l, l.texture_size[1] + dp(4)))
            self.content.add_widget(l_w)
            
            for d in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]:
                if d in ["Saturday", "Sunday"]: 
                    text_str = f"{d[:3]}: Rest"
                else:
                    a, t = get_rot(w, d)
                    m = "MAIN: DEADLIFT" if d=="Monday" else "MAIN: BENCH PRESS" if d=="Wednesday" else "MAIN: SQUAT" if d=="Friday" else None
                    
                    if w == 5: 
                        m = "LOWER DELOAD" if d=="Monday" else "UPPER DELOAD" if d=="Tuesday" else "MAIN: DEADLIFT PR" if d=="Wednesday" else "MAIN: BENCH PRESS PR" if d=="Thursday" else "MAIN: SQUAT PR"
                    
                    if w == 5:
                        if d in ["Monday", "Tuesday"]: 
                            text_str = f"{d[:3]}: {m}"
                        else: 
                            acc_type = "LOWER" if d in ["Wednesday", "Friday"] else "UPPER"
                            text_str = f"{d[:3]}: {m} | {acc_type} ACC"
                    else: 
                        text_str = f"{d[:3]}: {m} | {t} ACC" if m else f"{d[:3]}: {t} ACC"
                
                l_d = Label(text=text_str, font_size='15sp', color=WHITE, size_hint_y=None, halign='center', valign='middle')
                l_d.bind(width=lambda *x, l=l_d: l.setter('text_size')(l, (l.width, None)))
                l_d.bind(texture_size=lambda *x, l=l_d: l.setter('height')(l, l.texture_size[1] + dp(2)))
                self.content.add_widget(l_d)
                
            self.content.add_widget(Widget(size_hint_y=None, height=dp(15)))


class CustomSel(BaseScreen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.back_target = 'menu'
        self.selected_exercises = []
        self.ex_buttons = {}

        self.scroll = ScrollView(size_hint=(1, 1))
        self.content = GridLayout(cols=1, spacing=dp(10), size_hint_y=None, padding=[0, dp(10), 0, dp(10)])
        self.content.bind(minimum_height=self.content.setter('height'))
        self.scroll.add_widget(self.content)
        self.content_area.add_widget(self.scroll)

        action_bar = BoxLayout(size_hint_y=None, height=dp(55), spacing=dp(10))
        self.btn_clear = Button(text="CLEAR", font_size=BTN_TEXT_SIZE, size_hint_x=0.35, background_color=RED)
        self.btn_clear.bind(on_release=self.clear_selections)
        action_bar.add_widget(self.btn_clear)

        self.btn_start = Button(text="START WORKOUT", font_size=BTN_TEXT_SIZE, size_hint_x=0.65, background_color=GRAY)
        self.btn_start.bind(on_release=self.start_workout)
        action_bar.add_widget(self.btn_start)
        self.main_layout.add_widget(action_bar, index=1)

    def on_enter(self):
        self.scroll.scroll_y = 1
        self.ex_buttons = {}
        self.content.clear_widgets()

        self.content.add_widget(Label(text="CUSTOM WORKOUT", font_size='24sp', bold=True, size_hint_y=None, height=dp(50)))

        self.content.add_widget(Label(text="MAIN LIFTS", font_size='20sp', bold=True, color=CYAN, size_hint_y=None, height=dp(40)))
        for ml in ["Bench Press", "Deadlift", "Squat"]:
            self.content.add_widget(Label(text=ml, font_size='18sp', bold=True, color=YELLOW, size_hint_y=None, height=dp(30)))
            
            vol_pct = "50%" if ml == "Deadlift" else "60%"
            vol_t = "4m" if ml in ["Squat", "Deadlift"] else "3m"
            for label_txt, key_val in [
                ("90% (3x3) | 5m Rest", f"{ml}|90"),
                ("70% (3x6) | 3m Rest", f"{ml}|70"),
                (f"Volume ({vol_pct} 3x10) | {vol_t} Rest", f"{ml}|Vol")
            ]:
                b = Button(
                    text=label_txt,
                    font_size=BTN_TEXT_SIZE,
                    size_hint_y=None,
                    height=dp(50),
                    background_color=BLUE if key_val in self.selected_exercises else GRAY
                )
                b.bind(on_release=lambda instance, e=key_val: self.toggle_ex(instance, e))
                self.ex_buttons[key_val] = b
                self.content.add_widget(b)

        for part in ["UPPER BODY", "LOWER BODY"]:
            self.content.add_widget(Widget(size_hint_y=None, height=dp(10)))
            self.content.add_widget(Label(text=part, font_size='20sp', bold=True, color=CYAN, size_hint_y=None, height=dp(40)))
            for cat, exercises in CATS[part].items():
                self.content.add_widget(Label(text=cat, font_size='18sp', bold=True, color=YELLOW, size_hint_y=None, height=dp(30)))
                for ex in exercises:
                    sub_list = ["Abduction", "Adduction"] if ex == "Abduction & adduction" else [ex]
                    for sub_ex in sub_list:
                        b = Button(
                            text=sub_ex,
                            font_size=BTN_TEXT_SIZE,
                            size_hint_y=None,
                            height=dp(50),
                            background_color=BLUE if sub_ex in self.selected_exercises else GRAY
                        )
                        b.bind(on_release=lambda instance, e=sub_ex: self.toggle_ex(instance, e))
                        self.ex_buttons[sub_ex] = b
                        self.content.add_widget(b)

        self.update_start_btn()

    def clear_selections(self, instance):
        self.selected_exercises = []
        for b in self.ex_buttons.values():
            b.background_color = GRAY
        self.update_start_btn()

    def toggle_ex(self, instance, ex):
        if ex in self.selected_exercises:
            self.selected_exercises.remove(ex)
            instance.background_color = GRAY
        else:
            self.selected_exercises.append(ex)
            instance.background_color = BLUE
        self.update_start_btn()

    def update_start_btn(self):
        if self.selected_exercises:
            self.btn_start.background_color = GREEN
        else:
            self.btn_start.background_color = GRAY

    def _selected_pip_keys(self):
        keys = set()
        for ex_raw in self.selected_exercises:
            if "|" in ex_raw:
                ml, intensity = ex_raw.split("|")
                keys.add(f"Custom_{ml}_{intensity}")
                keys.add(f"Warmup_Custom_{ml}")
            else:
                keys.add(f"Custom_{ex_raw}")
        return keys

    def _launch_custom(self, reset=False):
        if reset:
            for k in self._selected_pip_keys():
                MarioData["Pip_Progress"].pop(k, None)
            clear_global_rest(only_if_ctx="Custom")
            MarioData.setdefault("Timers", {}).setdefault("Cardio", {}).pop("Custom", None)
            save_d()
        ws = App.get_running_app().root.get_screen('custom_work')
        ws.load_workout(list(self.selected_exercises))
        self.manager.current = 'custom_work'

    def start_workout(self, instance):
        if not self.selected_exercises:
            return
        keys = self._selected_pip_keys()
        has_progress = any(any(MarioData.get("Pip_Progress", {}).get(k, [])) for k in keys)
        if not has_progress:
            self._launch_custom(reset=False)
            return

        p = Popup(title="CUSTOM WORKOUT", size_hint=(0.9, 0.5))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        l = Label(
            text="Previous set progress was found for selected exercises.\n\nStart fresh or resume where you left off?",
            halign='center',
            valign='middle',
            font_size='18sp',
            color=WHITE
        )
        l.bind(size=l.setter('text_size'))
        c.add_widget(l)

        b = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        b.add_widget(Button(text="START FRESH", font_size=BTN_TEXT_SIZE, background_color=RED, on_release=lambda x: [p.dismiss(), self._launch_custom(reset=True)]))
        b.add_widget(Button(text="RESUME", font_size=BTN_TEXT_SIZE, background_color=GREEN, on_release=lambda x: [p.dismiss(), self._launch_custom(reset=False)]))
        c.add_widget(b)
        p.content = c
        p.open()


class CustomWorkView(BaseScreen):
    def __init__(self, **kw):
        self.back_target = 'custom_sel'
        self.timer_seconds, self.timer_running = 0, False
        self.cardio_seconds, self.cardio_running = -300, False
        super().__init__(**kw)
        self.custom_exercises = []

        self.main_layout.clear_widgets()
        self.content_area = BoxLayout(orientation='vertical', spacing=dp(10))

        self.scroll = ScrollView(size_hint=(1, 1))
        self.content = GridLayout(cols=1, spacing=dp(10), size_hint_y=None, padding=[0,dp(10),0,dp(10)])
        self.content.bind(minimum_height=self.content.setter('height'))
        self.scroll.add_widget(self.content)
        self.main_layout.add_widget(self.scroll)

        self.wl_timer_bar = Label(text="REST TIMER READY", font_size='20sp', bold=True, color=BLUE, size_hint_y=None, height=dp(35))
        self.cd_timer_bar = Label(text="CARDIO READY", font_size='20sp', bold=True, color=BLUE, size_hint_y=None, height=dp(35))

        top_btns = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        top_btns.add_widget(Button(text="RESET SETS", font_size=BTN_TEXT_SIZE, size_hint_x=0.5, background_color=RED, on_release=self.reset_custom_sets))
        top_btns.add_widget(Button(text="INSTRUCTIONS", font_size=BTN_TEXT_SIZE, size_hint_x=0.5, on_release=self.show_instructions))
        self.main_layout.add_widget(top_btns)
        
        nb = Button(text="Personal Notes", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50))
        nb.bind(on_release=self.go_to_notes)
        self.main_layout.add_widget(nb)
        
        self.nav_bar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        self.back_btn = Button(text="Back", font_size=BTN_TEXT_SIZE, background_color=BLUE, on_release=self.safe_exit)
        self.nav_bar.add_widget(self.back_btn)
        
        self.menu_btn = Button(text="Main Menu", font_size=BTN_TEXT_SIZE, background_color=BLUE, on_release=lambda x: self.safe_exit(target='menu'))
        self.nav_bar.add_widget(self.menu_btn)
        self.main_layout.add_widget(self.nav_bar)

    def on_enter(self):
        super().on_enter()
        Clock.unschedule(self.update_wl_timer)
        Clock.unschedule(self.update_cd_timer)
        if self.custom_exercises:
            self.render_custom()

    def on_leave(self):
        Clock.unschedule(self.update_wl_timer)
        Clock.unschedule(self.update_cd_timer)

    def add_lbl(self, t, b=False, c=WHITE):
        l = Label(text=t, bold=b, color=c, size_hint_y=None, halign='center', valign='middle')
        l.bind(width=lambda *x: l.setter('text_size')(l, (l.width, None)))
        l.bind(texture_size=lambda *x: l.setter('height')(l, l.texture_size[1]))
        self.content.add_widget(l)

    def safe_exit(self, target='custom_sel'):
        if target == 'menu': 
            setattr(self.manager, 'current', 'menu')
        else: 
            self.go_back(None)

    def show_instructions(self, i):
        notes = [NOTE_MAIN, NOTE_ACC]
        full_text = "\n\n".join(notes) + "\n\n" + NOTE_ALL
        
        age = int(MarioData["Stats"].get("Age", 27))
        rhr = int(MarioData["Stats"].get("Resting HR", 60))
        max_hr = max(rhr + 1, 220 - age)
        hrr = max(1, max_hr - rhr)
        def k_calc(p): return int((hrr * p) + rhr)
        
        c_text = f"\n\n[b]CARDIO RULES[/b]\nHeart Rate Zones track intensity using the Karvonen (Heart Rate Reserve) formula: (HRR x %) + Resting HR. Zone 2 (60-70% HRR) is targeted to build endurance and mitochondrial efficiency without causing fatigue that interferes with lifting.\n\nCalculated Zones (Max HR: {max_hr}, Resting HR: {rhr})\nZone 1 (50-60% HRR): {k_calc(0.5)}-{k_calc(0.6)} bpm\nZone 2 (60-70% HRR): {k_calc(0.6)}-{k_calc(0.7)} bpm (Target)\nZone 3 (70-80% HRR): {k_calc(0.7)}-{k_calc(0.8)} bpm\nZone 4 (80-90% HRR): {k_calc(0.8)}-{k_calc(0.9)} bpm\nZone 5 (90-100% HRR): {k_calc(0.9)}-{max_hr} bpm"
        
        p = Popup(title="INSTRUCTIONS", size_hint=(0.9, 0.8))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        sl = ScrollView()
        
        lb = Label(text=full_text + c_text, markup=True, size_hint_y=None, halign='left', valign='top')
        lb.bind(width=lambda*x: lb.setter('text_size')(lb, (lb.width, None)))
        lb.bind(texture_size=lambda*x: lb.setter('height')(lb, lb.texture_size[1]))
        sl.add_widget(lb)
        c.add_widget(sl)
        
        c.add_widget(Button(text="CLOSE", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=p.dismiss))
        p.content = c
        p.open()

    def go_to_notes(self, i): 
        setattr(self.manager.get_screen('notes'), 'back_target', 'custom_work')
        self.manager.current = 'notes'

    def load_workout(self, exercises):
        self.custom_exercises = exercises
        self.scroll.scroll_y = 1
        if self.manager and self.manager.current == 'custom_work':
            Clock.unschedule(self.update_wl_timer)
            Clock.unschedule(self.update_cd_timer)
            self.render_custom()

    def start_wl_timer(self, seconds, save=True, key=None):
        if save:
            timers = MarioData.setdefault("Timers", {})
            timers["Global_Rest"] = time.time() + seconds
            timers["Global_Rest_Context"] = "Custom"
            timers["Global_Rest_Key"] = key
            save_d()
        Clock.unschedule(self.update_wl_timer)
        self.timer_seconds = seconds
        self.timer_running = True
        self.wl_timer_bar.color = BLUE
        Clock.schedule_interval(self.update_wl_timer, 1)
        self.update_wl_timer(0)

    def update_wl_timer(self, dt):
        end_time = get_active_rest_end("Custom")
        if end_time is None:
            Clock.unschedule(self.update_wl_timer)
            self.timer_running = False
            self.wl_timer_bar.text = "REST TIMER READY"
            self.wl_timer_bar.color = BLUE
            return
        self.timer_seconds = int(end_time - time.time())

        if self.timer_seconds <= 0:
            self.wl_timer_bar.color = RED
            m, s = divmod(abs(self.timer_seconds), 60)
            self.wl_timer_bar.text = f"REST COMPLETE +{m:02}:{s:02}"
        else:
            self.wl_timer_bar.color = BLUE
            m, s = divmod(self.timer_seconds, 60)
            self.wl_timer_bar.text = f"RESTING [{m:02}:{s:02}]"

    def handle_cardio_click(self, instance):
        if self.cardio_running:
            p = Popup(title="RESTART CARDIO", size_hint=(0.9, 0.45))
            c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
            l = Label(text="Cardio timer is already running.\nRestart from the 5-minute warmup?", halign='center', valign='middle', font_size='18sp', color=WHITE)
            l.bind(size=l.setter('text_size'))
            c.add_widget(l)
            b = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
            b.add_widget(Button(text="YES", font_size=BTN_TEXT_SIZE, background_color=RED, on_release=lambda x: [p.dismiss(), self.start_cardio()]))
            b.add_widget(Button(text="NO", font_size=BTN_TEXT_SIZE, on_release=p.dismiss))
            c.add_widget(b)
            p.content = c
            p.open()
        else:
            self.start_cardio()

    def start_cardio(self, save=True):
        if save: 
            MarioData.setdefault("Timers", {}).setdefault("Cardio", {})["Custom"] = time.time() + 1500
            save_d()
            
        self.cardio_seconds = -300 if save else self.cardio_seconds
        self.cardio_running = True
        self.cd_timer_bar.color = BLUE
        if hasattr(self, 'c_btn'): 
            self.c_btn.background_color = GREEN
            self.c_btn.text = "RESTART CARDIO"
            
        Clock.unschedule(self.update_cd_timer)
        Clock.schedule_interval(self.update_cd_timer, 1)
        self.update_cd_timer(0)

    def update_cd_timer(self, dt):
        end_time = MarioData.get("Timers", {}).get("Cardio", {}).get("Custom")
        if end_time: 
            self.cardio_seconds = int(1200 - (end_time - time.time()))
        else: 
            self.cardio_seconds += 1
            
        if self.cardio_seconds >= 1200: 
            self.cd_timer_bar.text = "CARDIO COMPLETE"
            self.cd_timer_bar.color = GREEN
            self.cardio_running = False
            Clock.unschedule(self.update_cd_timer)
            MarioData.setdefault("Timers", {}).setdefault("Cardio", {}).pop("Custom", None)
            save_d()
        else: 
            m, s = divmod(abs(self.cardio_seconds), 60)
            ts = f"{m:02}:{s:02}"
            self.cd_timer_bar.text = f"WARMUP -{ts}" if self.cardio_seconds < 0 else f"CARDIO {ts}"
        
        if not self.cardio_running and hasattr(self, 'c_btn'): 
            self.c_btn.background_color = GRAY
            self.c_btn.text = "START CARDIO"

    def is_all_pips_done(self):
        if not self.custom_exercises:
            return False
        for ex_raw in self.custom_exercises:
            if "|" in ex_raw:
                ml_name, intensity = ex_raw.split("|")
                key = f"Custom_{ml_name}_{intensity}"
                req = 3
            else:
                key = f"Custom_{ex_raw}"
                req = 4

            if key not in MarioData["Pip_Progress"]:
                return False
            pips = MarioData["Pip_Progress"][key]
            if len(pips) < req or not all(pips[:req]):
                return False
        return True

    def handle_pip(self, instance, pip_key, index, rest_time, is_last_of_ex=False):
        if pip_key not in MarioData["Pip_Progress"]:
            MarioData["Pip_Progress"][pip_key] = []
        lst = MarioData["Pip_Progress"][pip_key]

        while len(lst) <= index:
            lst.append(False)

        if index > 0 and not lst[index-1]:
            return

        if lst[index]:
            return

        lst[index] = True
        save_d()
        instance.mark_done()
        Clock.unschedule(self.update_wl_timer)

        if self.is_all_pips_done():
            self.timer_running = False
            self.wl_timer_bar.text = "WEIGHTLIFTING COMPLETE"
            self.wl_timer_bar.color = GREEN
            clear_global_rest(only_if_ctx="Custom")
            save_d()
            return

        if is_last_of_ex:
            self.timer_running = False
            self.wl_timer_bar.text = "REST TIMER READY"
            self.wl_timer_bar.color = BLUE
            clear_global_rest(only_if_ctx="Custom")
            save_d()
        else:
            self.start_wl_timer(rest_time, key=pip_key)

    def add_pips(self, layout, count, rest, key):
        row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        states = MarioData["Pip_Progress"].get(key, [])
        while len(states) < count:
            states.append(False)
        for i in range(count):
            b = PipButton(text=str(i+1))
            if states[i]:
                b.mark_done()
            b.bind(on_release=lambda x, idx=i, l=(i==count-1): self.handle_pip(x, key, idx, rest, l))
            row.add_widget(b)
        layout.add_widget(row)

    def reset_custom_warmup(self, ml):
        w_key = f"Warmup_Custom_{ml}"
        if w_key in MarioData["Pip_Progress"]:
            MarioData["Pip_Progress"][w_key] = [False] * len(MarioData["Pip_Progress"][w_key])
        clear_global_rest(only_if_key=w_key, only_if_ctx="Custom")
        save_d()
        warm_screen = App.get_running_app().root.get_screen('warm')
        if getattr(warm_screen, 'pips_key', None) == w_key:
            warm_screen.reset_internal_state()

    def reset_custom_sets(self, i):
        p = Popup(title="RESET SETS", size_hint=(0.9, 0.8))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        scr = ScrollView(size_hint=(1, 1))
        
        g = GridLayout(cols=1, spacing=dp(10), size_hint_y=None)
        g.bind(minimum_height=g.setter('height'))

        seen_mls = []
        for ex_raw in self.custom_exercises:
            if "|" in ex_raw:
                ml_name = ex_raw.split("|")[0]
                if ml_name not in seen_mls:
                    seen_mls.append(ml_name)

        for ml_name in seen_mls:
            b_warm = Button(text=f"RESET {ml_name.upper()} WARM UP", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50))
            b_warm.bind(on_release=lambda x, ml=ml_name: [self.reset_custom_warmup(ml), self.render_custom(), p.dismiss()])
            g.add_widget(b_warm)

        for ex_raw in self.custom_exercises:
            if "|" in ex_raw:
                ml_name, intensity = ex_raw.split("|")
                k = f"Custom_{ml_name}_{intensity}"
                name = f"{ml_name} ({intensity}%)" if intensity != "Vol" else f"{ml_name} (Vol)"
            else:
                k = f"Custom_{ex_raw}"
                name = ex_raw
                
            b = Button(text=f"RESET {name}", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50))
            b.bind(on_release=lambda x, fk=k: [
                MarioData["Pip_Progress"].update({fk: [False]*len(MarioData["Pip_Progress"].get(fk, []))}), 
                clear_global_rest(only_if_key=fk, only_if_ctx="Custom"), 
                save_d(), 
                self.render_custom(), 
                p.dismiss()
            ])
            g.add_widget(b)

        rc = Button(text="RESET CARDIO", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), background_color=GRAY)
        rc.bind(on_release=lambda x: [
            Clock.unschedule(self.update_cd_timer), 
            setattr(self, 'cardio_seconds', -300), 
            setattr(self, 'cardio_running', False), 
            MarioData.setdefault("Timers", {}).setdefault("Cardio", {}).pop("Custom", None), 
            save_d(), 
            setattr(self.cd_timer_bar, 'text', 'CARDIO READY'), 
            setattr(self.cd_timer_bar, 'color', BLUE), 
            setattr(self.c_btn, 'background_color', GRAY) if hasattr(self, 'c_btn') else None, 
            setattr(self.c_btn, 'text', 'START CARDIO') if hasattr(self, 'c_btn') else None,
            p.dismiss()
        ])
        g.add_widget(rc)
        
        scr.add_widget(g)
        c.add_widget(scr)
        c.add_widget(Button(text="CANCEL", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=p.dismiss))
        p.content = c
        p.open()

    def render_custom(self):
        self.content.clear_widgets()
        self.timer_seconds = 0
        self.timer_running = False

        is_complete = self.is_all_pips_done()
        if is_complete:
             self.wl_timer_bar.text = "WEIGHTLIFTING COMPLETE"
             self.wl_timer_bar.color = GREEN
        else:
             self.wl_timer_bar.text = "REST TIMER READY"
             self.wl_timer_bar.color = BLUE
             
        self.cardio_seconds = -300
        self.cardio_running = False
        self.cd_timer_bar.text = "CARDIO READY"
        self.cd_timer_bar.color = BLUE

        if self.wl_timer_bar.parent:
            self.main_layout.remove_widget(self.wl_timer_bar)
        if self.cd_timer_bar.parent: 
            self.main_layout.remove_widget(self.cd_timer_bar)

        Clock.unschedule(self.update_wl_timer)
        Clock.unschedule(self.update_cd_timer)
        
        self.main_layout.add_widget(self.cd_timer_bar, index=len(self.main_layout.children)-1)
        self.main_layout.add_widget(self.wl_timer_bar, index=len(self.main_layout.children)-1)

        t_wl = get_active_rest_end("Custom")
        if not is_complete and t_wl:
            self.start_wl_timer(int(t_wl - time.time()), save=False)
            
        t_cd = MarioData.get("Timers", {}).get("Cardio", {}).get("Custom")
        if t_cd: 
            self.cardio_seconds = int(1200 - (t_cd - time.time()))
            self.start_cardio(save=False)

        l_top = Label(text="CUSTOM WORKOUT", font_size='24sp', bold=True, color=WHITE, size_hint_y=None, halign='center', valign='middle')
        l_top.bind(width=lambda *x, l_ref=l_top: l_ref.setter('text_size')(l_ref, (l_ref.width, None)))
        l_top.bind(texture_size=lambda *x, l_ref=l_top: l_ref.setter('height')(l_ref, l_ref.texture_size[1] + dp(10)))
        self.content.add_widget(l_top)

        unit = get_unit()
        shown_warmups = set()
        for ex_raw in self.custom_exercises:
            if "|" in ex_raw:
                ml_name, intensity = ex_raw.split("|")
                if ml_name not in shown_warmups:
                    shown_warmups.add(ml_name)
                    warmup_key = f"Warmup_Custom_{ml_name}"
                    warm_pips = MarioData["Pip_Progress"].get(warmup_key, [])
                    warm_done = len(warm_pips) >= 3 and all(warm_pips[:3])
                    wb = Button(text=f"WARMUP: {ml_name.upper()}", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), background_color=GREEN if warm_done else GRAY)
                    wb.bind(on_release=lambda x, lft_name=ml_name: [
                        App.get_running_app().root.get_screen('warm').load(lft_name, 0, "Custom", back_target='custom_work'),
                        setattr(self.manager, 'current', 'warm')
                    ])
                    self.content.add_widget(wb)

                k = f"Custom_{ml_name}_{intensity}"
                p = MarioData["PRs"].get(ml_name, 0)
                
                if intensity == "90":
                    wt = calc_working_weight(p, 0.9)
                    rp = "3x3"
                    tm = 300
                    det = "(90%) | 5m rest"
                elif intensity == "70":
                    wt = calc_working_weight(p, 0.7)
                    rp = "3x6"
                    tm = 180
                    det = "(70%) | 3m rest"
                else: 
                    if ml_name == "Deadlift":
                        vol_pct, vol_t, vol_s = 0.5, 240, "4m"
                    elif ml_name == "Squat":
                        vol_pct, vol_t, vol_s = 0.6, 240, "4m"
                    else:
                        vol_pct, vol_t, vol_s = 0.6, 180, "3m"
                    
                    wt = calc_working_weight(p, vol_pct)
                    rp = "3x10"
                    tm = vol_t
                    det = f"({int(vol_pct*100)}%) | {vol_s} rest"
                
                pm = plt(wt, True)
                pct = det.split(" |")[0] if "|" in det and "%" in det else ""
                clean_det = det.replace(pct, "").replace("|", "").strip()
                
                l = Label(text=f"{ml_name}: {rp} @ {fmt_w(wt)} {unit} {pct}\n{clean_det} {pm}", bold=True, size_hint_y=None, halign='center', valign='bottom')
            
            else:
                ex = ex_raw
                k = f"Custom_{ex}"
                raw_lbs = MarioData["Accessory_Weights"].get(ex, 0)
                if ex in ["Hip thrust", "RDLs"]:
                    wt = rnd_plate_accessory(raw_lbs, "barbell")
                    pm = plt(wt, True)
                elif ex in ["Dips", "Pull ups"]:
                    wt = rnd_plate_accessory(raw_lbs, "added")
                    pm = plt(wt, False)
                else:
                    wt = to_display_val(raw_lbs)
                    pm = ""

                rp = "4x10"
                tm = 120
                det = "| 2m rest"
                lbl_txt = format_acc_label(ex, wt, rp, det, pm, unit, is_deload=False)
                l = Label(text=lbl_txt, bold=True, size_hint_y=None, halign='center', valign='bottom')

            l.bind(width=lambda *x, l_ref=l: l_ref.setter('text_size')(l_ref, (l_ref.width, None)))
            l.bind(texture_size=lambda *x, l_ref=l: l_ref.setter('height')(l_ref, l_ref.texture_size[1]))

            b = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(5))
            b.bind(minimum_height=b.setter('height'))
            b.add_widget(l)
            self.add_pips(b, 3 if "3x" in rp else 4, tm, k)
            self.content.add_widget(b)
            
        self.add_lbl(f"(OPTIONAL) CARDIO: 5m WARMUP + 20m ZONE 2\nMin HR: {get_hr_target()} bpm (Zone 2)", True, GREEN)
        
        self.c_btn = Button(
            text="RESTART CARDIO" if self.cardio_running else "START CARDIO",
            font_size=BTN_TEXT_SIZE,
            size_hint_y=None,
            height=dp(50),
            background_color=GREEN if self.cardio_running else GRAY
        )
        self.c_btn.bind(on_release=self.handle_cardio_click)
        self.content.add_widget(self.c_btn)


class WorkView(BaseScreen):
    def __init__(self, **kw):
        self.back_target = 'day'
        self.curr_w, self.curr_d = 1, "Monday"
        self._last_rendered_ctx = None
        self.timer_seconds, self.timer_running = 0, False
        self.cardio_seconds, self.cardio_running = -300, False
        super().__init__(**kw)
        self.sel = [] 
        self.w5_random_exercises = []
        
        self.main_layout.clear_widgets()
        self.content_area = BoxLayout(orientation='vertical', spacing=dp(10))
        
        self.scroll = ScrollView(size_hint=(1, 1))
        self.content = GridLayout(cols=1, spacing=dp(10), size_hint_y=None, padding=[0,dp(10),0,dp(10)])
        self.content.bind(minimum_height=self.content.setter('height'))
        self.scroll.add_widget(self.content)
        
        self.wl_timer_bar = Label(text="REST TIMER READY", font_size='20sp', bold=True, color=BLUE, size_hint_y=None, height=dp(35))
        self.cd_timer_bar = Label(text="CARDIO READY", font_size='20sp', bold=True, color=BLUE, size_hint_y=None, height=dp(35))
        
        self.top_btns = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        self.top_btns.add_widget(Button(text="RESET SETS", font_size=BTN_TEXT_SIZE, size_hint_x=0.5, background_color=RED, on_release=self.reset_set_menu))
        self.top_btns.add_widget(Button(text="INSTRUCTIONS", font_size=BTN_TEXT_SIZE, size_hint_x=0.5, on_release=self.show_instructions))
        
        self.notes_btn = Button(text="Personal Notes", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50))
        self.notes_btn.bind(on_release=self.go_to_notes)
        
        self.nav_bar = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        self.back_btn = Button(text="Back", font_size=BTN_TEXT_SIZE, background_color=BLUE, on_release=self.safe_exit)
        self.nav_bar.add_widget(self.back_btn)
        
        self.menu_btn = Button(text="Main Menu", font_size=BTN_TEXT_SIZE, background_color=BLUE, on_release=lambda x: self.safe_exit(target='menu'))
        self.nav_bar.add_widget(self.menu_btn)

        self.main_layout.add_widget(self.scroll)
        self.main_layout.add_widget(self.top_btns)
        self.main_layout.add_widget(self.notes_btn)
        self.main_layout.add_widget(self.nav_bar)

    def add_lbl(self, t, b=False, c=WHITE):
        l = Label(text=t, bold=b, color=c, size_hint_y=None, halign='center', valign='middle')
        l.bind(width=lambda *x: l.setter('text_size')(l, (l.width, None)))
        l.bind(texture_size=lambda *x: l.setter('height')(l, l.texture_size[1]))
        self.content.add_widget(l)

    def on_enter(self):
        super().on_enter()
        Clock.unschedule(self.update_wl_timer)
        Clock.unschedule(self.update_cd_timer)
        self.render(self.curr_w, self.curr_d)

    def on_leave(self):
        Clock.unschedule(self.update_wl_timer)
        Clock.unschedule(self.update_cd_timer)

    def safe_exit(self, target='day'):
        self.manager.get_screen('day').refresh_buttons() 
        if target == 'menu': 
            setattr(self.manager, 'current', 'menu')
        else: 
            self.go_back(None)

    def edit_w5_pr_goal(self, lft):
        curr_goal = MarioData.get("W5_Goals", {}).get(lft, MarioData["PRs"].get(lft, 0) * 1.05)
        disp_goal = fmt_w(rnd_display(to_display_val(curr_goal)))
        UpdatePopup(
            f"{lft} PR WEIGHT ({get_unit().upper()})",
            lambda val, pop: self.save_w5_pr_goal(lft, val, pop),
            hint_text=f"Current: {disp_goal} {get_unit()}",
            initial_text=disp_goal
        ).open()

    def save_w5_pr_goal(self, lft, text, p):
        goal_lbs = validate_w5_pr_input(lft, text, p)
        if goal_lbs is None:
            return
        MarioData.setdefault("W5_Goals", {})[lft] = goal_lbs
        save_d()
        p.dismiss()
        self.render(self.curr_w, self.curr_d)

    def confirm_random_exit(self, target):
        p = Popup(title="RANDOMIZE ACCESSORIES", size_hint=(0.9, 0.5))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        l = Label(text="You are about to randomize your accessory exercises. Do you want to randomize again?", halign='center', valign='middle', font_size='20sp', color=WHITE)
        l.bind(size=l.setter('text_size'))
        c.add_widget(l)
        
        b = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        b.add_widget(Button(text="YES", font_size=BTN_TEXT_SIZE, background_color=RED, on_release=lambda x: self.re_randomize_w5(target, p)))
        b.add_widget(Button(text="NO", font_size=BTN_TEXT_SIZE, on_release=p.dismiss))
        c.add_widget(b)
        
        p.content = c
        p.open()

    def open_swap_menu(self, instance):
        w, d = self.curr_w, self.curr_d
        items = []
        if w == 5 and d in ["Monday", "Tuesday"]:
            for ex in getattr(self, 'sel', []):
                _, mg, _ = get_muscle_group_info(ex)
                if mg:
                    items.append((mg, ex))
        elif w == 5:
            for ex in getattr(self, 'w5_random_exercises', []):
                _, mg, _ = get_muscle_group_info(ex)
                if mg:
                    items.append((mg, ex))
        else:
            acc, _ = get_day_accessories(w, d)
            items = list(acc.items())

        if not items:
            return

        p = Popup(title="CHANGE ACCESSORY", size_hint=(0.9, 0.8))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))

        lbl = Label(text="Select an accessory to swap within the same muscle group:", size_hint_y=None, halign='center', valign='middle')
        lbl.bind(width=lambda *x: lbl.setter('text_size')(lbl, (lbl.width, None)))
        lbl.bind(texture_size=lambda *x: lbl.setter('height')(lbl, lbl.texture_size[1] + dp(5)))
        c.add_widget(lbl)

        scr = ScrollView(size_hint=(1, 1))
        g = GridLayout(cols=1, spacing=dp(10), size_hint_y=None)
        g.bind(minimum_height=g.setter('height'))

        for mg, ex in items:
            b = Button(text=f"{mg}: {ex}", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50))
            b.bind(on_release=lambda x, m=mg, e=ex: [p.dismiss(), self.open_swap_choices(m, e)])
            g.add_widget(b)

        scr.add_widget(g)
        c.add_widget(scr)
        c.add_widget(Button(text="CANCEL", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=p.dismiss))
        p.content = c
        p.open()

    def open_swap_choices(self, mg, curr_ex):
        w, d = self.curr_w, self.curr_d
        _, _, ex_list = get_muscle_group_info(curr_ex)

        if w == 5 and d in ["Monday", "Tuesday"]:
            existing = set(getattr(self, 'sel', []))
            orig_ex = None
        elif w == 5:
            existing = set(getattr(self, 'w5_random_exercises', []))
            orig_ex = None
        else:
            existing = set(get_day_accessories(w, d)[0].values())
            orig_ex = get_rot(w, d)[0].get(mg)

        options = [e for e in ex_list if e != curr_ex and e not in existing]

        p = Popup(title=f"SWAP {mg.upper()}", size_hint=(0.9, 0.7))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))

        lbl = Label(text=f"Current: {curr_ex}\nChoose a replacement:", size_hint_y=None, halign='center', valign='middle')
        lbl.bind(width=lambda *x: lbl.setter('text_size')(lbl, (lbl.width, None)))
        lbl.bind(texture_size=lambda *x: lbl.setter('height')(lbl, lbl.texture_size[1] + dp(5)))
        c.add_widget(lbl)

        scr = ScrollView(size_hint=(1, 1))
        g = GridLayout(cols=1, spacing=dp(10), size_hint_y=None)
        g.bind(minimum_height=g.setter('height'))

        if not options:
            empty_lbl = Label(text="All exercises in this muscle group are already in today's workout.", size_hint_y=None, halign='center', valign='middle')
            empty_lbl.bind(width=lambda *x: empty_lbl.setter('text_size')(empty_lbl, (empty_lbl.width, None)))
            empty_lbl.bind(texture_size=lambda *x: empty_lbl.setter('height')(empty_lbl, empty_lbl.texture_size[1] + dp(10)))
            g.add_widget(empty_lbl)
        else:
            for alt in options:
                label_txt = f"{alt} (Default)" if alt == orig_ex else alt
                b = Button(text=label_txt, font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50))
                b.bind(on_release=lambda x, new_ex=alt: self.apply_accessory_swap(mg, curr_ex, new_ex, p))
                g.add_widget(b)

        scr.add_widget(g)
        c.add_widget(scr)
        c.add_widget(Button(text="CANCEL", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=p.dismiss))
        p.content = c
        p.open()

    def apply_accessory_swap(self, mg, old_ex, new_ex, popup):
        w, d = self.curr_w, self.curr_d
        ctx = f"{w}_{d}"
        popup.dismiss()

        if old_ex == "Abduction & adduction":
            removed_keys = [f"{w}_{d}_Abduction", f"{w}_{d}_Adduction"]
            for rk in removed_keys:
                MarioData["Pip_Progress"].pop(rk, None)
        else:
            removed_keys = [f"{w}_{d}_{old_ex}"]
            MarioData["Pip_Progress"].pop(removed_keys[0], None)

        clear_global_rest(only_if_key=removed_keys, only_if_ctx=ctx)

        if w == 5 and d in ["Monday", "Tuesday"]:
            sel_key = f"{w}_{d}"
            cur_list = list(MarioData.get("Selections", {}).get(sel_key, self.sel))
            if old_ex in cur_list:
                cur_list[cur_list.index(old_ex)] = new_ex
                MarioData.setdefault("Selections", {})[sel_key] = cur_list
                self.sel = cur_list
        elif w == 5:
            cur_list = list(MarioData.get("W5_Random", {}).get(d, self.w5_random_exercises))
            if old_ex in cur_list:
                cur_list[cur_list.index(old_ex)] = new_ex
                MarioData.setdefault("W5_Random", {})[d] = cur_list
                self.w5_random_exercises = cur_list
        else:
            day_key = f"{w}_{d}"
            orig_ex = get_rot(w, d)[0].get(mg)
            day_swaps = MarioData.setdefault("Swaps", {}).setdefault(day_key, {})
            if new_ex == orig_ex:
                day_swaps.pop(mg, None)
            else:
                day_swaps[mg] = new_ex

        save_d()
        self.render(w, d)

    def go_to_notes(self, i): 
        setattr(self.manager.get_screen('notes'), 'back_target', 'work')
        self.manager.current = 'notes'

    def show_instructions(self, i):
        w, d = self.curr_w, self.curr_d
        notes = [NOTE_DELOAD] if w == 5 and d in ["Monday", "Tuesday"] else [NOTE_PR, NOTE_DELOAD] if w == 5 else [NOTE_MAIN, NOTE_ACC] if d in ["Monday", "Wednesday", "Friday"] else [NOTE_ACC]
        full_text = "\n\n".join(notes) + "\n\n" + NOTE_ALL
        
        age = int(MarioData["Stats"].get("Age", 27))
        rhr = int(MarioData["Stats"].get("Resting HR", 60))
        max_hr = max(rhr + 1, 220 - age)
        hrr = max(1, max_hr - rhr)
        def k_calc(p): return int((hrr * p) + rhr)
        
        c_text = f"\n\n[b]CARDIO RULES[/b]\nHeart Rate Zones track intensity using the Karvonen (Heart Rate Reserve) formula: (HRR x %) + Resting HR. Zone 2 (60-70% HRR) is targeted to build endurance and mitochondrial efficiency without causing fatigue that interferes with lifting.\n\nCalculated Zones (Max HR: {max_hr}, Resting HR: {rhr})\nZone 1 (50-60% HRR): {k_calc(0.5)}-{k_calc(0.6)} bpm\nZone 2 (60-70% HRR): {k_calc(0.6)}-{k_calc(0.7)} bpm (Target)\nZone 3 (70-80% HRR): {k_calc(0.7)}-{k_calc(0.8)} bpm\nZone 4 (80-90% HRR): {k_calc(0.8)}-{k_calc(0.9)} bpm\nZone 5 (90-100% HRR): {k_calc(0.9)}-{max_hr} bpm"
        
        p = Popup(title="INSTRUCTIONS", size_hint=(0.9, 0.8))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        sl = ScrollView()
        
        lb = Label(text=full_text + c_text, markup=True, size_hint_y=None, halign='left', valign='top')
        lb.bind(width=lambda*x: lb.setter('text_size')(lb, (lb.width, None)))
        lb.bind(texture_size=lambda*x: lb.setter('height')(lb, lb.texture_size[1]))
        sl.add_widget(lb)
        c.add_widget(sl)
        
        c.add_widget(Button(text="CLOSE", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=p.dismiss))
        p.content = c
        p.open()

    def start_wl_timer(self, seconds, save=True, key=None):
        ctx = f"{self.curr_w}_{self.curr_d}"
        if save: 
            timers = MarioData.setdefault("Timers", {})
            timers["Global_Rest"] = time.time() + seconds
            timers["Global_Rest_Context"] = ctx
            timers["Global_Rest_Key"] = key
            save_d()
        Clock.unschedule(self.update_wl_timer)
        self.timer_seconds = seconds
        self.timer_running = True
        self.wl_timer_bar.color = BLUE
        Clock.schedule_interval(self.update_wl_timer, 1)
        self.update_wl_timer(0)
    
    def update_wl_timer(self, dt):
        ctx = f"{self.curr_w}_{self.curr_d}"
        end_time = get_active_rest_end(ctx)
        if end_time is None:
            Clock.unschedule(self.update_wl_timer)
            self.timer_running = False
            self.wl_timer_bar.text = "REST TIMER READY"
            self.wl_timer_bar.color = BLUE
            return
        self.timer_seconds = int(end_time - time.time())
            
        if self.timer_seconds <= 0: 
            self.wl_timer_bar.color = RED
            m, s = divmod(abs(self.timer_seconds), 60)
            self.wl_timer_bar.text = f"REST COMPLETE +{m:02}:{s:02}"
        else: 
            self.wl_timer_bar.color = BLUE
            m, s = divmod(self.timer_seconds, 60)
            self.wl_timer_bar.text = f"RESTING [{m:02}:{s:02}]"

    def handle_cardio_click(self, instance):
        if self.cardio_running:
            p = Popup(title="RESTART CARDIO", size_hint=(0.9, 0.45))
            c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
            l = Label(text="Cardio timer is already running.\nRestart from the 5-minute warmup?", halign='center', valign='middle', font_size='18sp', color=WHITE)
            l.bind(size=l.setter('text_size'))
            c.add_widget(l)
            b = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
            b.add_widget(Button(text="YES", font_size=BTN_TEXT_SIZE, background_color=RED, on_release=lambda x: [p.dismiss(), self.start_cardio()]))
            b.add_widget(Button(text="NO", font_size=BTN_TEXT_SIZE, on_release=p.dismiss))
            c.add_widget(b)
            p.content = c
            p.open()
        else:
            self.start_cardio()

    def start_cardio(self, save=True):
        ctx = f"{self.curr_w}_{self.curr_d}"
        if save: 
            MarioData.setdefault("Timers", {}).setdefault("Cardio", {})[ctx] = time.time() + 1500
            save_d()
            
        self.cardio_seconds = -300 if save else self.cardio_seconds
        self.cardio_running = True
        self.cd_timer_bar.color = BLUE
        if hasattr(self, 'c_btn'): 
            self.c_btn.background_color = GREEN
            self.c_btn.text = "RESTART CARDIO"
            
        Clock.unschedule(self.update_cd_timer)
        Clock.schedule_interval(self.update_cd_timer, 1)
        self.update_cd_timer(0)

    def update_cd_timer(self, dt):
        ctx = f"{self.curr_w}_{self.curr_d}"
        end_time = MarioData.get("Timers", {}).get("Cardio", {}).get(ctx)
        if end_time: 
            self.cardio_seconds = int(1200 - (end_time - time.time()))
        else: 
            self.cardio_seconds += 1
            
        if self.cardio_seconds >= 1200: 
            self.cd_timer_bar.text = "CARDIO COMPLETE"
            self.cd_timer_bar.color = GREEN
            self.cardio_running = False
            Clock.unschedule(self.update_cd_timer)
            MarioData.setdefault("Timers", {}).setdefault("Cardio", {}).pop(ctx, None)
            save_d()
        else: 
            m, s = divmod(abs(self.cardio_seconds), 60)
            ts = f"{m:02}:{s:02}"
            self.cd_timer_bar.text = f"WARMUP -{ts}" if self.cardio_seconds < 0 else f"CARDIO {ts}"
        
        if not self.cardio_running and hasattr(self, 'c_btn'): 
            self.c_btn.background_color = GRAY
            self.c_btn.text = "START CARDIO"

    def is_all_pips_done(self):
        return is_day_complete(self.curr_w, self.curr_d)

    def handle_pip(self, instance, pip_key, index, rest_time, is_last_of_ex=False):
        if pip_key not in MarioData["Pip_Progress"]: 
            MarioData["Pip_Progress"][pip_key] = []
        lst = MarioData["Pip_Progress"][pip_key]
        
        while len(lst) <= index: 
            lst.append(False)
            
        if index > 0 and not lst[index-1]: 
            return
            
        if lst[index]: 
            return
            
        lst[index] = True
        save_d()
        instance.mark_done()
        Clock.unschedule(self.update_wl_timer)
        ctx = f"{self.curr_w}_{self.curr_d}"
        
        if self.is_all_pips_done():
            self.timer_running = False
            self.wl_timer_bar.text = "WEIGHTLIFTING COMPLETE"
            self.wl_timer_bar.color = GREEN
            clear_global_rest(only_if_ctx=ctx)
            save_d()
            if self.curr_w == 5 and self.curr_d == "Friday": 
                self.check_cycle_reset()
            return

        if is_last_of_ex:
            self.timer_running = False
            self.wl_timer_bar.text = "REST TIMER READY"
            self.wl_timer_bar.color = BLUE
            clear_global_rest(only_if_ctx=ctx)
            save_d()
        else:
            self.start_wl_timer(rest_time, key=pip_key)
        
    def add_pips(self, layout, count, rest, key):
        row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50)) 
        states = MarioData["Pip_Progress"].get(key, [])
        while len(states) < count: 
            states.append(False)
        for i in range(count):
            b = PipButton(text=str(i+1))
            if states[i]: 
                b.mark_done()
            b.bind(on_release=lambda x, idx=i, l=(i==count-1): self.handle_pip(x, key, idx, rest, l))
            row.add_widget(b)
        layout.add_widget(row)

    def reset_w5_selection(self, instance):
        p = Popup(title="CHANGE SELECTIONS", size_hint=(0.9, 0.5))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        
        l = Label(text="You are about to change your selection of accessory exercises. This will reset your sets for this day. Do you want to change selections?", halign='center', valign='middle', font_size='20sp', color=WHITE)
        l.bind(size=l.setter('text_size'))
        c.add_widget(l)
        
        b = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        b.add_widget(Button(text="YES", font_size=BTN_TEXT_SIZE, background_color=RED, on_release=lambda x: self.do_reset_w5_selection(p)))
        b.add_widget(Button(text="NO", font_size=BTN_TEXT_SIZE, on_release=p.dismiss))
        c.add_widget(b)
        
        p.content = c
        p.open()

    def do_reset_w5_selection(self, p):
        p.dismiss()
        ctx = f"{self.curr_w}_{self.curr_d}"
        for ex in self.sel:
            if ex == "Abduction & adduction":
                MarioData["Pip_Progress"].pop(f"{self.curr_w}_{self.curr_d}_Abduction", None)
                MarioData["Pip_Progress"].pop(f"{self.curr_w}_{self.curr_d}_Adduction", None)
            else:
                MarioData["Pip_Progress"].pop(f"{self.curr_w}_{self.curr_d}_{ex}", None)
        if f"{self.curr_w}_{self.curr_d}" in MarioData.get("Selections", {}): 
            del MarioData["Selections"][f"{self.curr_w}_{self.curr_d}"]
        clear_global_rest(only_if_ctx=ctx)
        
        save_d()
        self.w5_selection_done = False
        self.sel = []
        self.scroll.scroll_y = 1
        self.render(self.curr_w, self.curr_d)
        
    def re_randomize_w5(self, d, p):
        old_rands = list(MarioData.get("W5_Random", {}).get(d, []))
        if d in MarioData.get("W5_Random", {}): 
            del MarioData["W5_Random"][d]
        removed_keys = []
        for ex in old_rands:
            if ex == "Abduction & adduction":
                removed_keys.extend([f"5_{d}_Abduction", f"5_{d}_Adduction"])
            else:
                removed_keys.append(f"5_{d}_{ex}")
        for k in removed_keys:
            MarioData["Pip_Progress"].pop(k, None)
        clear_global_rest(only_if_key=removed_keys, only_if_ctx=f"5_{d}")
        save_d()
        p.dismiss()
        self.w5_random_exercises = []
        self.render(self.curr_w, self.curr_d)

    def reset_day_warmup(self, w, d, ml):
        w_key = f"Warmup_{w}_{d}_{ml}"
        ctx = f"{w}_{d}"
        if w_key in MarioData["Pip_Progress"]:
            MarioData["Pip_Progress"][w_key] = [False] * len(MarioData["Pip_Progress"][w_key])
        opt_key = f"{w_key}_Opt"
        if opt_key in MarioData["Pip_Progress"]:
            MarioData["Pip_Progress"][opt_key] = [False]
        clear_global_rest(only_if_key=w_key, only_if_ctx=ctx)
        save_d()
        warm_screen = App.get_running_app().root.get_screen('warm')
        if getattr(warm_screen, 'pips_key', None) == w_key:
            warm_screen.reset_internal_state()

    def reset_set_menu(self, i):
        p = Popup(title="RESET SETS", size_hint=(0.9, 0.8))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        scr = ScrollView(size_hint=(1, 1))
        
        g = GridLayout(cols=1, spacing=dp(10), size_hint_y=None)
        g.bind(minimum_height=g.setter('height'))
        
        w, d = self.curr_w, self.curr_d
        ctx = f"{w}_{d}"
        if w == 5:
            warm_ml = "Deadlift" if d == "Wednesday" else "Bench Press" if d == "Thursday" else "Squat" if d == "Friday" else None
        else:
            warm_ml = {"Monday": "Deadlift", "Wednesday": "Bench Press", "Friday": "Squat"}.get(d)
        
        if warm_ml:
            b_warm = Button(text="RESET WARM UP", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50))
            b_warm.bind(on_release=lambda x, ml=warm_ml: [self.reset_day_warmup(w, d, ml), self.render(w, d), p.dismiss()])
            g.add_widget(b_warm)
        
        ex_keys = []
        
        if w == 5:
            if d in ["Monday", "Tuesday"]:
                for x in getattr(self, 'sel', []): 
                     if x == "Abduction & adduction":
                         ex_keys.append(("Abduction", f"{w}_{d}_Abduction"))
                         ex_keys.append(("Adduction", f"{w}_{d}_Adduction"))
                     else:
                         ex_keys.append((x, f"{w}_{d}_{x}"))
            else:
                lft = "Deadlift" if d=="Wednesday" else "Bench Press" if d=="Thursday" else "Squat"
                ex_keys.append((f"{lft} PR", f"{w}_{d}_{lft}_PR"))
                if self.w5_random_exercises:
                    for x in self.w5_random_exercises: 
                        if x == "Abduction & adduction":
                             ex_keys.append(("Abduction", f"{w}_{d}_Abduction"))
                             ex_keys.append(("Adduction", f"{w}_{d}_Adduction"))
                        else:
                             ex_keys.append((x, f"{w}_{d}_{x}"))
        else:
            ml = {"Monday": "Deadlift", "Wednesday": "Bench Press", "Friday": "Squat"}.get(d)
            if ml: 
                ex_keys.append((f"MAIN: {ml}", f"{w}_{d}_{ml}_Str"))
                ex_keys.append((f"MAIN: {ml} (Vol)", f"{w}_{d}_{ml}_Vol"))
                
            acc, tp = get_day_accessories(w, d)
            if acc:
                for v in acc.values(): 
                    if v == "Abduction & adduction":
                         ex_keys.append(("Abduction", f"{w}_{d}_Abduction"))
                         ex_keys.append(("Adduction", f"{w}_{d}_Adduction"))
                    else:
                         ex_keys.append((v, f"{w}_{d}_{v}"))
                             
        for name, key in ex_keys:
            b = Button(text=f"RESET {name}", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50))
            b.bind(on_release=lambda x, fk=key: [
                MarioData["Pip_Progress"].update({fk: [False]*len(MarioData["Pip_Progress"].get(fk, []))}),
                clear_global_rest(only_if_key=fk, only_if_ctx=ctx),
                save_d(),
                self.render(w, d),
                p.dismiss()
            ])
            g.add_widget(b)
            
        rc = Button(text="RESET CARDIO", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), background_color=GRAY)
        rc.bind(on_release=lambda x: [
            Clock.unschedule(self.update_cd_timer),
            setattr(self, 'cardio_seconds', -300),
            setattr(self, 'cardio_running', False),
            MarioData.setdefault("Timers", {}).setdefault("Cardio", {}).pop(ctx, None),
            save_d(),
            setattr(self.cd_timer_bar, 'text', 'CARDIO READY'),
            setattr(self.cd_timer_bar, 'color', BLUE),
            setattr(self.c_btn, 'background_color', GRAY) if hasattr(self, 'c_btn') else None,
            setattr(self.c_btn, 'text', 'START CARDIO') if hasattr(self, 'c_btn') else None,
            p.dismiss()
        ])
        g.add_widget(rc)
        
        scr.add_widget(g)
        c.add_widget(scr)
        c.add_widget(Button(text="CANCEL", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=p.dismiss))
        p.content = c
        p.open()

    def check_cycle_reset(self):
        if is_day_complete(5, "Friday"): 
            App.get_running_app().root.get_screen('menu').init_pip_reset(None)

    def toggle_w5_deload(self, instance, ex, sel_key):
        if ex in self.sel:
            self.sel.remove(ex)
            instance.background_color = GRAY
        else:
            self.sel.append(ex)
            instance.background_color = BLUE
        self.save_selection_state(sel_key, 4)
        if self.w5_selection_done:
            self.scroll.scroll_y = 1
            self.render(self.curr_w, self.curr_d)

    def render(self, w, d):
        if self._last_rendered_ctx != (w, d):
            self.scroll.scroll_y = 1
            self._last_rendered_ctx = (w, d)
        self.curr_w, self.curr_d = w, d
        self.content.clear_widgets()
        self.timer_seconds = 0
        self.timer_running = False
        
        is_complete = self.is_all_pips_done()
        if is_complete:
             self.wl_timer_bar.text = "WEIGHTLIFTING COMPLETE"
             self.wl_timer_bar.color = GREEN
        else:
             self.wl_timer_bar.text = "REST TIMER READY"
             self.wl_timer_bar.color = BLUE
             
        self.cardio_seconds = -300
        self.cardio_running = False
        self.cd_timer_bar.text = "CARDIO READY"
        self.cd_timer_bar.color = BLUE
        
        Clock.unschedule(self.update_wl_timer)
        Clock.unschedule(self.update_cd_timer)
            
        l_top = Label(text=f"WEEK {w} | {d.upper()}", font_size='24sp', bold=True, size_hint_y=None, halign='center', valign='middle')
        l_top.bind(width=lambda *x: l_top.setter('text_size')(l_top, (l_top.width, None)))
        l_top.bind(texture_size=lambda *x: l_top.setter('height')(l_top, l_top.texture_size[1]))
        self.content.add_widget(l_top)
        
        is_selection_mode = False
        main_l, acc_l = [], []
        sel_key = f"{w}_{d}"
        unit = get_unit()
        
        if w == 5 and d in ["Monday", "Tuesday"]:
             tp = "LOWER" if d == "Monday" else "UPPER"
             saved = MarioData.get("Selections", {}).get(sel_key)
             
             if saved: 
                 self.sel = list(saved)
                 if len(self.sel) == 4:
                     self.w5_selection_done = True
                 
             if not getattr(self, 'w5_selection_done', False): 
                 is_selection_mode = True
                 self.add_lbl(f"PICK 4 {tp} DELOAD", True, BLUE)
                 for m, ex in CATS[f"{tp} BODY"].items():
                     self.add_lbl(m, True, YELLOW)
                     for e in ex:
                         b = Button(
                             text=e,
                             font_size=BTN_TEXT_SIZE,
                             size_hint_y=None,
                             height=dp(50),
                             background_color=BLUE if e in self.sel else GRAY
                         )
                         b.bind(on_release=lambda inst, x=e, sk=sel_key: self.toggle_w5_deload(inst, x, sk))
                         self.content.add_widget(b)
             else:
                 for x in self.sel: 
                    if x == "Abduction & adduction":
                        acc_l.append(("Abduction", calc_working_weight(MarioData['Accessory_Weights'].get("Abduction",0), 0.6), "3x10", 120, "(60%) | 2m rest", x))
                        acc_l.append(("Adduction", calc_working_weight(MarioData['Accessory_Weights'].get("Adduction",0), 0.6), "3x10", 120, "(60%) | 2m rest", x))
                    else:
                        acc_l.append((x, calc_working_weight(MarioData['Accessory_Weights'].get(x,0), 0.6), "3x10", 120, "(60%) | 2m rest", x))
                 self.content.add_widget(Button(text="Change Selections", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=self.reset_w5_selection))

        elif w == 5:
             if d in MarioData.get("W5_Random", {}):
                 self.w5_random_exercises = MarioData["W5_Random"][d]
             else:
                 random.seed(None)
                 lft_for_tp = "Deadlift" if d=="Wednesday" else "Bench Press" if d=="Thursday" else "Squat"
                 acc_tp = "LOWER" if lft_for_tp in ["Deadlift", "Squat"] else "UPPER"
                 self.w5_random_exercises = random.sample(ALL_EX[acc_tp], 3)
                 MarioData.setdefault("W5_Random", {})[d] = self.w5_random_exercises
                 save_d()
             
             lft = "Deadlift" if d=="Wednesday" else "Bench Press" if d=="Thursday" else "Squat"
             if lft in MarioData.get("W5_Goals", {}):
                 goal = rnd_display(to_display_val(MarioData["W5_Goals"][lft]))
             else:
                 goal = calc_working_weight(MarioData["PRs"].get(lft, 0), 1.05)
             self.content.add_widget(Button(text="Randomize Accessories", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=lambda x: self.confirm_random_exit(d)))
             self.add_lbl(f"PR ATTEMPT: {lft.upper()}", True, RED)
             self.content.add_widget(Button(text="Edit PR Goal", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=lambda x, lft_name=lft: self.edit_w5_pr_goal(lft_name)))
             
             warmup_key = f"Warmup_{w}_{d}_{lft}"
             warm_pips = MarioData["Pip_Progress"].get(warmup_key, [])
             warm_done = len(warm_pips) >= 4 and all(warm_pips[:4])
             wb = Button(text="WARMUP", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), background_color=GREEN if warm_done else GRAY)
             
             wb.bind(on_release=lambda x, lft_name=lft, curr_w=w, curr_d=d: [
                 App.get_running_app().root.get_screen('warm').load(lft_name, curr_w, curr_d, back_target='work'), 
                 setattr(self.manager, 'current', 'warm')
             ])
             
             self.content.add_widget(wb)
             
             main_l.append((lft, goal, "1x1", 300, "", f"{lft}_PR"))
             for x in self.w5_random_exercises: 
                if x == "Abduction & adduction":
                    acc_l.append(("Abduction", calc_working_weight(MarioData['Accessory_Weights'].get("Abduction",0), 0.6), "3x10", 120, "(60%) | 2m rest", x))
                    acc_l.append(("Adduction", calc_working_weight(MarioData['Accessory_Weights'].get("Adduction",0), 0.6), "3x10", 120, "(60%) | 2m rest", x))
                else:
                    acc_l.append((x, calc_working_weight(MarioData['Accessory_Weights'].get(x,0), 0.6), "3x10", 120, "(60%) | 2m rest", x))
        
        else:
            ml_name = {"Monday": "Deadlift", "Wednesday": "Bench Press", "Friday": "Squat"}.get(d)
            if ml_name:
                p = MarioData["PRs"][ml_name]
                s1 = 0.9 if w in [2,4] else 0.7
                r1 = "3x3" if s1==0.9 else "3x6"
                t1 = 300 if s1==0.9 else 180
                main_l.append((ml_name, calc_working_weight(p, s1), r1, t1, f"({int(s1*100)}%) | {t1//60}m rest", f"{ml_name}_Str"))
                
                if ml_name == "Deadlift":
                    vol_pct, vol_t, vol_s = 0.5, 240, "4m"
                elif ml_name == "Squat":
                    vol_pct, vol_t, vol_s = 0.6, 240, "4m"
                else:
                    vol_pct, vol_t, vol_s = 0.6, 180, "3m"
                    
                main_l.append((ml_name, calc_working_weight(p, vol_pct), "3x10", vol_t, f"({int(vol_pct*100)}%) | {vol_s} rest", f"{ml_name}_Vol"))
                
            acc, tp = get_day_accessories(w, d)
            if acc:
                for v in acc.values(): 
                    if v == "Abduction & adduction":
                         acc_l.append(("Abduction", to_display_val(MarioData['Accessory_Weights'].get("Abduction",0)), "4x10", 120, "| 2m rest", v))
                         acc_l.append(("Adduction", to_display_val(MarioData['Accessory_Weights'].get("Adduction",0)), "4x10", 120, "| 2m rest", v))
                    else:
                         raw_lbs = MarioData['Accessory_Weights'].get(v, 0)
                         if v in ["Hip thrust", "RDLs"]:
                             wt_disp = rnd_plate_accessory(raw_lbs, "barbell")
                         elif v in ["Dips", "Pull ups"]:
                             wt_disp = rnd_plate_accessory(raw_lbs, "added")
                         else:
                             wt_disp = to_display_val(raw_lbs)
                         acc_l.append((v, wt_disp, "4x10", 120, "| 2m rest", v))

        self.main_layout.clear_widgets()
        self.main_layout.add_widget(self.scroll)
        if not is_selection_mode:
            self.main_layout.add_widget(self.wl_timer_bar)
            self.main_layout.add_widget(self.cd_timer_bar)
            self.main_layout.add_widget(self.top_btns)
            self.main_layout.add_widget(self.notes_btn)
        self.main_layout.add_widget(self.nav_bar)

        if not is_selection_mode:
            curr_ctx = f"{w}_{d}"
            t_wl = get_active_rest_end(curr_ctx)
            if not is_complete and t_wl: 
                self.start_wl_timer(int(t_wl - time.time()), save=False)
            
            t_cd = MarioData.get("Timers", {}).get("Cardio", {}).get(curr_ctx)
            if t_cd: 
                self.cardio_seconds = int(1200 - (t_cd - time.time()))
                self.start_cardio(save=False)

            if main_l and w != 5:
                self.add_lbl(f"MAIN: {main_l[0][0].upper()}", True, CYAN)
                warmup_key = f"Warmup_{w}_{d}_{main_l[0][0]}"
                warm_pips = MarioData["Pip_Progress"].get(warmup_key, [])
                warm_done = len(warm_pips) >= 3 and all(warm_pips[:3])
                wb = Button(text="WARMUP", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), background_color=GREEN if warm_done else GRAY)
                
                wb.bind(on_release=lambda x, lft_name=main_l[0][0], curr_w=w, curr_d=d: [
                    App.get_running_app().root.get_screen('warm').load(lft_name, curr_w, curr_d, back_target='work'), 
                    setattr(self.manager, 'current', 'warm')
                ])
                
                self.content.add_widget(wb)
            
            for n, wt, rp, tm, det, k in main_l:
                pct = ""
                if w != 5:
                    pct = "(90%)" if "3x3" in rp else "(70%)" if "3x6" in rp else f"({int(vol_pct*100)}%)"
                
                clean_det = det.replace(pct, "").replace("|", "").strip()
                
                l = Label(text=f"{n}: {rp} @ {fmt_w(wt)} {unit} {pct}\n{clean_det} {plt(wt, True)}", bold=True, size_hint_y=None, halign='center', valign='bottom')
                l.bind(width=lambda *x, l_ref=l: l_ref.setter('text_size')(l_ref, (l_ref.width, None)))
                l.bind(texture_size=lambda *x, l_ref=l: l_ref.setter('height')(l_ref, l_ref.texture_size[1]))
                
                b = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(5))
                b.bind(minimum_height=b.setter('height'))
                b.add_widget(l)
                self.add_pips(b, 3 if "3x" in rp else 1, tm, f"{w}_{d}_{k}")
                self.content.add_widget(b)
                
            if acc_l:
                header = f"ACCESSORIES: {tp if 'tp' in locals() else ('LOWER' if d in ['Monday', 'Wednesday', 'Friday'] else 'UPPER')}"
                if w == 5: 
                    header = f"DELOAD: {tp}" if d in ["Monday", "Tuesday"] else "DELOAD: " + ("UPPER" if d == "Thursday" else "LOWER")
                self.add_lbl(header, True, CYAN)
                self.content.add_widget(Button(text="Change Accessory", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=self.open_swap_menu))
                
                for n, wt, rp, tm, det, k in acc_l:
                    pm = plt(wt, True) if n in ["Hip thrust", "RDLs"] else plt(wt, False) if n in ["Dips", "Pull ups"] else ""
                    lbl_txt = format_acc_label(n, wt, rp, det, pm, unit, is_deload=(w == 5))
                    l = Label(text=lbl_txt, bold=True, size_hint_y=None, halign='center', valign='bottom')
                    l.bind(width=lambda *x, l_ref=l: l_ref.setter('text_size')(l_ref, (l_ref.width, None)))
                    l.bind(texture_size=lambda *x, l_ref=l: l_ref.setter('height')(l_ref, l_ref.texture_size[1]))
                    
                    b = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(5))
                    b.bind(minimum_height=b.setter('height'))
                    b.add_widget(l)
                    
                    pip_key_final = f"{w}_{d}_Abduction" if n == "Abduction" else f"{w}_{d}_Adduction" if n == "Adduction" else f"{w}_{d}_{k}"
                    self.add_pips(b, 4 if "4x" in rp else 3, tm, pip_key_final)
                    self.content.add_widget(b)
            
            self.add_lbl(f"(OPTIONAL) CARDIO: 5m WARMUP + 20m ZONE 2\nMin HR: {get_hr_target()} bpm (Zone 2)", True, GREEN)
            
            self.c_btn = Button(
                text="RESTART CARDIO" if self.cardio_running else "START CARDIO",
                font_size=BTN_TEXT_SIZE,
                size_hint_y=None,
                height=dp(50),
                background_color=GREEN if self.cardio_running else GRAY
            )
            self.c_btn.bind(on_release=self.handle_cardio_click)
            self.content.add_widget(self.c_btn)
    
    def save_selection_state(self, key, limit):
        if len(self.sel) == limit: 
            MarioData.setdefault("Selections", {})[key] = list(self.sel)
            save_d()
            self.w5_selection_done = True
        else: 
            self.w5_selection_done = False


class WarmupView(BaseScroll):
    def __init__(self, **kw):
        self.back_target = 'work'
        super().__init__(**kw)
        self.timer_bar = Label(text="REST TIMER READY", font_size='20sp', bold=True, color=BLUE, size_hint_y=None, height=dp(35))
        self.main_layout.add_widget(self.timer_bar, index=1)
        self.timer_running = False
        
        top_btns = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        top_btns.add_widget(Button(text="RESET SETS", font_size=BTN_TEXT_SIZE, size_hint_x=0.5, background_color=RED, on_release=self.reset_warmup_popup))
        top_btns.add_widget(Button(text="INSTRUCTIONS", font_size=BTN_TEXT_SIZE, size_hint_x=0.5, on_release=self.show_instructions))
        self.main_layout.add_widget(top_btns, index=1)
        
        nb = Button(text="Personal Notes", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50))
        nb.bind(on_release=self.go_to_notes)
        self.main_layout.add_widget(nb, index=1)

        self.menu_btn = Button(text="Main Menu", font_size=BTN_TEXT_SIZE, background_color=BLUE, on_release=lambda x: setattr(self.manager, 'current', 'menu'))
        self.nav_bar.add_widget(self.menu_btn)
        
        self.pips_state = []
        self.pip_buttons = []
        self.opt_btn = None
        self.ctx = None

    def on_enter(self):
        super().on_enter()
        if hasattr(self, 'lift') and hasattr(self, 'day'):
            self._render_warmup()

    def on_leave(self):
        Clock.unschedule(self.update_timer)

    def go_to_notes(self, i): 
        setattr(self.manager.get_screen('notes'), 'back_target', 'warm')
        self.manager.current = 'notes'

    def show_instructions(self, i):
        t = "[b]WARMUP RULES[/b]\n\nPrepare the joints and CNS. Do not fatigue yourself."
        p = Popup(title="INSTRUCTIONS", size_hint=(0.9, 0.5))
        c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        sl = ScrollView()
        lb = Label(text=t, markup=True, size_hint_y=None, halign='left', valign='top')
        lb.bind(width=lambda *x: lb.setter('text_size')(lb, (lb.width, None)))
        lb.bind(texture_size=lambda *x: lb.setter('height')(lb, lb.texture_size[1]))
        sl.add_widget(lb)
        c.add_widget(sl)
        c.add_widget(Button(text="CLOSE", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=p.dismiss))
        p.content = c
        p.open()

    def reset_warmup_popup(self, i):
        p = Popup(title="RESET WARMUP", size_hint=(0.9, 0.5))
        c = BoxLayout(orientation='vertical', padding=dp(20), spacing=dp(20))
        
        c.add_widget(Label(text="Reset all warmup sets?", halign='center', font_size='20sp'))
        b = BoxLayout(spacing=dp(20), size_hint_y=None, height=dp(50))
        b.add_widget(Button(text="YES", font_size=BTN_TEXT_SIZE, background_color=RED, on_release=lambda x: [p.dismiss(), self.reset_internal_state()]))
        b.add_widget(Button(text="NO", font_size=BTN_TEXT_SIZE, on_release=p.dismiss))
        c.add_widget(b)
        
        p.content = c
        p.open()

    def reset_internal_state(self):
        Clock.unschedule(self.update_timer)
        self.timer_seconds = 0
        self.timer_running = False
        self.timer_bar.text = "REST TIMER READY"
        self.timer_bar.color = BLUE
        if hasattr(self, 'pips_key'): 
            clear_global_rest(only_if_key=self.pips_key, only_if_ctx=self.ctx)
            MarioData["Pip_Progress"][self.pips_key] = [False] * len(self.pips_state)
        if hasattr(self, 'opt_key') and self.opt_key in MarioData["Pip_Progress"]:
            MarioData["Pip_Progress"][self.opt_key] = [False]
        save_d()
        self.pips_state = [False] * len(self.pips_state) 
        for b in self.pip_buttons: 
            b.reset("1")
        if self.opt_btn:
            self.opt_btn.reset("OPTIONAL")

    def handle_opt_pip(self, btn):
        if btn.is_done:
            return
        btn.mark_done()
        MarioData["Pip_Progress"][self.opt_key] = [True]
        save_d()

    def load(self, lift, week, day, back_target='work'):
        self.lift, self.week, self.day = lift, week, day
        self.back_target = back_target
        self.ctx = "Custom" if day == "Custom" else f"{week}_{day}"
        if self.manager and self.manager.current == 'warm':
            self._render_warmup()

    def _render_warmup(self):
        lift, week, day = self.lift, self.week, self.day
        self.content.clear_widgets()
        Clock.unschedule(self.update_timer)
        
        unit = get_unit()
        bar_w = empty_bar_weight()
        self.timer_bar.text = "REST TIMER READY"
        self.timer_bar.color = BLUE
        self.add_lbl(f"{lift.upper()} WARMUP", '24sp', True)
        self.add_lbl(f"Current PR: {fmt_w(to_display_val(MarioData['PRs'].get(lift, 0)))} {unit}", '18sp', True)
        
        self.pips_key = f"Warmup_Custom_{lift}" if day == "Custom" else f"Warmup_{week}_{day}_{lift}"
        self.opt_key = f"{self.pips_key}_Opt"
        self.opt_btn = None
        
        w_base = MarioData['PRs'].get(lift, 0)
        if week == 5: 
            w_base = MarioData.get("W5_Goals", {}).get(lift, w_base)
        
        sets = [
            ("Empty Bar", bar_w, "10 reps"),
            ("50%", max(bar_w, calc_working_weight(w_base, 0.5)), "5 reps"),
            ("70%", max(bar_w, calc_working_weight(w_base, 0.7)), "3 reps")
        ]
        if week == 5: 
            sets.append(("90%", max(bar_w, calc_working_weight(w_base, 0.9)), "1 rep"))
        
        saved_pips = MarioData["Pip_Progress"].get(self.pips_key, [])
        while len(saved_pips) < len(sets): 
            saved_pips.append(False)
        self.pips_state = saved_pips
        self.pip_buttons = []
        
        for i, (n, w, r) in enumerate(sets):
            l = Label(text=f"{n}: {fmt_w(w)} {unit} x {r} {plt(w, True)}", bold=True, size_hint_y=None, halign='center', valign='bottom')
            l.bind(width=lambda *x, l_ref=l: l_ref.setter('text_size')(l_ref, (l_ref.width, None)))
            l.bind(texture_size=lambda *x, l_ref=l: l_ref.setter('height')(l_ref, l_ref.texture_size[1]))
            
            b = BoxLayout(orientation='vertical', size_hint_y=None, spacing=dp(5))
            b.bind(minimum_height=b.setter('height'))
            b.add_widget(l)
            
            row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10)) 
            btn = PipButton(text="1")
            self.pip_buttons.append(btn)
            if self.pips_state[i]: 
                btn.mark_done()
            btn.bind(on_release=lambda x, idx=i, is_last=(i==len(sets)-1): self.handle_pip(x, idx, is_last))
            row.add_widget(btn)
            b.add_widget(row)
            self.content.add_widget(b)
        
        if week == 5 and lift == "Bench Press":
            b = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(155), padding=[0,0,0,0])
            hold_w = max(bar_w, calc_working_weight(w_base, 1.2))
            
            b.add_widget(Label(text="DO NOT ATTEMPT WITHOUT A SPOTTER", color=RED, bold=True, size_hint_y=None, height=dp(25)))
            b.add_widget(Label(text=f"PR WEIGHT 120% Hold: {fmt_w(hold_w)} {unit} x 8 sec\n{plt(hold_w, True)}", bold=True, size_hint_y=None, height=dp(45), halign='center'))
            b.add_widget(Label(text="Unrack, hold for 8s, re-rack. Prepares CNS for heavy load.", font_size='14sp', size_hint_y=None, height=dp(30)))
            
            row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10)) 
            opt_saved = MarioData["Pip_Progress"].get(self.opt_key, [False])
            opt_done = bool(opt_saved[0]) if opt_saved else False
            btn = PipButton(text="OPTIONAL")
            btn.background_color = GRAY
            if opt_done:
                btn.mark_done()
            btn.bind(on_release=self.handle_opt_pip)
            self.opt_btn = btn
            row.add_widget(btn)
            b.add_widget(row)
            self.content.add_widget(b)

        t_w = get_active_rest_end(self.ctx)
        if all(self.pips_state) and self.pips_state:
             self.timer_bar.text = "WARMUP COMPLETE"
             self.timer_bar.color = GREEN
        elif t_w: 
             self.run_timer(int(t_w - time.time()), save=False)

    def handle_pip(self, btn, index, is_last):
        if index > 0 and not self.pips_state[index-1]: 
            return
        if self.pips_state[index]: 
            return
            
        self.pips_state[index] = True
        btn.mark_done()
        MarioData["Pip_Progress"][self.pips_key] = self.pips_state
        save_d()
        Clock.unschedule(self.update_timer)
        
        if is_last:
            self.timer_running = False
            self.timer_bar.text = "WARMUP COMPLETE"
            self.timer_bar.color = GREEN
            clear_global_rest(only_if_ctx=self.ctx)
            save_d()
            if self.week == 5 and self.day == "Friday" and is_day_complete(5, "Friday"):
                App.get_running_app().root.get_screen('work').check_cycle_reset()
        else: 
            self.run_timer(180)

    def run_timer(self, seconds, save=True):
        if save: 
            timers = MarioData.setdefault("Timers", {})
            timers["Global_Rest"] = time.time() + seconds
            timers["Global_Rest_Context"] = self.ctx
            timers["Global_Rest_Key"] = self.pips_key
            save_d()
            
        Clock.unschedule(self.update_timer)
        self.timer_seconds = seconds
        self.timer_running = True
        self.timer_bar.color = BLUE
        Clock.schedule_interval(self.update_timer, 1)
        self.update_timer(0)

    def update_timer(self, dt):
        end_time = get_active_rest_end(self.ctx)
        if end_time is None:
            Clock.unschedule(self.update_timer)
            self.timer_running = False
            self.timer_bar.text = "REST TIMER READY"
            self.timer_bar.color = BLUE
            return
        self.timer_seconds = int(end_time - time.time())
        
        if self.timer_seconds <= 0:
            self.timer_bar.color = RED
            m, s = divmod(abs(self.timer_seconds), 60)
            self.timer_bar.text = f"REST COMPLETE +{m:02}:{s:02}"
        else:
            self.timer_bar.color = BLUE
            m, s = divmod(self.timer_seconds, 60)
            self.timer_bar.text = f"RESTING [{m:02}:{s:02}]"


class UpdateList(BaseScroll):
    def __init__(self, **kw): 
        self.back_target = 'u_mg'
        super().__init__(**kw)
        self.current_exercises = []
        self.nav_bar.add_widget(Button(text="Main Menu", font_size=BTN_TEXT_SIZE, background_color=BLUE, on_release=lambda x: setattr(self.manager, 'current', 'menu')))
        
    def load(self, lst):
        self.current_exercises = lst 
        self.content.clear_widgets()
        unit = get_unit()
        l = Label(text="Weights for accessories are 10 rep max weights that can be sustained for all 4 sets.", size_hint_y=None, halign='center', valign='middle')
        l.bind(width=lambda*x: l.setter('text_size')(l, (l.width, None)))
        l.bind(texture_size=lambda *x: l.setter('height')(l, l.texture_size[1] + dp(10)))
        self.content.add_widget(l) 
        
        for n in lst: 
            names = ["Abduction", "Adduction"] if n == "Abduction & adduction" else [n]
            for nm in names:
                curr_disp = fmt_w(to_display_val(MarioData['Accessory_Weights'].get(nm, 0)))
                b = BoxLayout(size_hint_y=None, height=dp(55), spacing=dp(10))
                b.add_widget(make_row_lbl(f"{nm}: {curr_disp} {unit}"))
                btn = Button(text="Edit", font_size=BTN_TEXT_SIZE, size_hint_x=0.3)
                btn.bind(on_release=lambda x, key=nm, init_v=curr_disp: UpdatePopup(key, lambda val, pop, k=key: self.sv(k, val, pop), initial_text=init_v).open())
                b.add_widget(btn)
                self.content.add_widget(b)
                
    def sv(self, k, v, p):
        if not v.strip():
            p.show_error("Please enter a weight.")
            return
        try:
            raw = float(v)
            if not math.isfinite(raw):
                p.show_error("Enter a valid number.")
                return
            is_bw_ex = k in BW_ACCESSORIES
            if is_bw_ex and raw < 0:
                p.show_error("Weight cannot be negative.")
                return
            if not is_bw_ex and raw <= 0:
                p.show_error("Weight must be greater than 0.")
                return
            max_w = get_max_lift_display()
            if raw > max_w:
                p.show_error(f"Weight cannot exceed {int(max_w)} {get_unit()}.")
                return
            MarioData['Accessory_Weights'][k] = from_display_val(raw)
            save_d()
            self.load(self.current_exercises)
            p.dismiss()
        except ValueError: 
            p.show_error("Enter a valid number.")

class UpdatePR(BaseScroll):
    def __init__(self, **kw):
        self.back_target = 'u_menu'
        super().__init__(**kw)
        self.nav_bar.add_widget(Button(text="Main Menu", font_size=BTN_TEXT_SIZE, background_color=BLUE, on_release=lambda x: setattr(self.manager, 'current', 'menu')))

    def on_enter(self):
        super().on_enter()
        self.content.clear_widgets()
        unit = get_unit()
        l = Label(text="Weights for big 3 are 1 rep max weights (your \"PR\").", size_hint_y=None, halign='center', valign='middle')
        l.bind(width=lambda*x: l.setter('text_size')(l, (l.width, None)))
        l.bind(texture_size=lambda *x: l.setter('height')(l, l.texture_size[1] + dp(10)))
        self.content.add_widget(l) 
        
        for k, v in MarioData['PRs'].items(): 
            curr_disp = fmt_w(to_display_val(v))
            b = BoxLayout(size_hint_y=None, height=dp(55), spacing=dp(10))
            b.add_widget(make_row_lbl(f"{k}: {curr_disp} {unit}"))
            btn = Button(text="Edit", font_size=BTN_TEXT_SIZE, size_hint_x=0.3)
            btn.bind(on_release=lambda x, key=k, init_v=curr_disp: UpdatePopup(key, lambda val, pop, target=key: self.sv(target, val, pop), initial_text=init_v).open())
            b.add_widget(btn)
            self.content.add_widget(b)
            
    def sv(self, k, v, p):
        if not v.strip():
            p.show_error("Please enter a weight.")
            return
        try:
            raw = float(v)
            if raw <= 0 or not math.isfinite(raw):
                p.show_error("Weight must be greater than 0.")
                return
            max_w = get_max_lift_display()
            if raw > max_w:
                p.show_error(f"Weight cannot exceed {int(max_w)} {get_unit()}.")
                return
            MarioData['PRs'][k] = from_display_val(raw)
            if k in MarioData.get("W5_Goals", {}): 
                del MarioData["W5_Goals"][k]
            save_d()
            self.on_enter()
            p.dismiss()
        except ValueError: 
            p.show_error("Enter a valid number.")

class UpdateCats(BaseScreen):
    def __init__(self, **kw):
        self.back_target = 'u_menu'
        super().__init__(**kw)
        self.nav_bar.add_widget(Button(text="Main Menu", font_size=BTN_TEXT_SIZE, background_color=BLUE, on_release=lambda x: setattr(self.manager, 'current', 'menu')))
        self.content_area.add_widget(Label(text="SELECT BODY PART", font_size='22sp', bold=True, size_hint_y=None, height=dp(60)))
        box = BoxLayout(orientation='vertical', spacing=dp(10), size_hint_y=None)
        box.bind(minimum_height=box.setter('height'))
        
        for p in ["UPPER BODY", "LOWER BODY"]: 
            b = Button(text=p, font_size='18sp', size_hint_y=None, height=dp(60))
            b.bind(on_release=lambda x, pt=p: [App.get_running_app().root.get_screen('u_mg').load(pt), setattr(self.manager, 'current', 'u_mg')])
            box.add_widget(b)
            
        anc = AnchorLayout(anchor_y='top')
        anc.add_widget(box)
        self.content_area.add_widget(anc)

class UpdateMuscleGroup(BaseScroll):
    def __init__(self, **kw): 
        self.back_target = 'u_cat'
        super().__init__(**kw)
        self.nav_bar.add_widget(Button(text="Main Menu", font_size=BTN_TEXT_SIZE, background_color=BLUE, on_release=lambda x: setattr(self.manager, 'current', 'menu')))
        
    def load(self, part):
        self.content.clear_widgets()
        self.content.add_widget(Label(text=part, font_size='22sp', bold=True, size_hint_y=None, height=dp(60))) 
        for m in CATS[part]:
            b = Button(text=m, font_size='18sp', size_hint_y=None, height=dp(60))
            b.bind(on_release=lambda x, mg=m: [App.get_running_app().root.get_screen('u_lst').load(CATS[part][mg]), setattr(self.manager, 'current', 'u_lst')])
            self.content.add_widget(b)

class NewUser(Screen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.layout = BoxLayout(orientation='vertical', padding=get_screen_padding(), spacing=dp(10))
        self.scroll = ScrollView()
        self.content = GridLayout(cols=1, spacing=dp(10), size_hint_y=None, padding=[0,dp(10),0,dp(10)])
        self.content.bind(minimum_height=self.content.setter('height'))
        self.scroll.add_widget(self.content)
        self.layout.add_widget(self.scroll)
        
        self.content.add_widget(Label(text="NEW USER", font_size='24sp', bold=True, size_hint_y=None, height=dp(50)))
        wl = Label(
            text="Pressing save will reset all weight data, workout progress, bodyweight logs, and personal notes.",
            color=RED,
            size_hint_y=None,
            halign='center',
            valign='middle'
        )
        wl.bind(width=lambda*x: wl.setter('text_size')(wl, (wl.width, None)))
        wl.bind(texture_size=lambda *x: wl.setter('height')(wl, wl.texture_size[1] + dp(10)))
        self.content.add_widget(wl)
        
        btns = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        btns.add_widget(Button(text="Back", font_size=BTN_TEXT_SIZE, background_color=BLUE, on_release=self.go_back))
        btns.add_widget(Button(text="SAVE", font_size=BTN_TEXT_SIZE, background_color=RED, on_release=self.confirm_save))
        self.layout.add_widget(btns)
        self.add_widget(self.layout)
        
        self.temp = {}
        self.lbls = {}
        
        for f in ["Bench Press", "Deadlift", "Squat", "Bodyweight", "Age", "Resting HR"]: 
            b = BoxLayout(size_hint_y=None, height=dp(55), spacing=dp(10))
            l = make_row_lbl(f"{f}: ...")
            self.lbls[f] = l
            b.add_widget(l)
            btn = Button(text="Edit", font_size=BTN_TEXT_SIZE, size_hint_x=0.3)
            btn.bind(on_release=lambda x, key=f: self.open_edit_popup(key))
            b.add_widget(btn)
            self.content.add_widget(b)

    def go_back(self, i=None):
        self.manager.current = 'menu'

    def open_edit_popup(self, key):
        flt = 'int' if key in ["Age", "Resting HR"] else 'float'
        if key in ["Bench Press", "Deadlift", "Squat", "Bodyweight"]:
            init_v = fmt_w(to_display_val(self.temp.get(key, 0)))
        else:
            init_v = str(int(self.temp.get(key, 0)))
        UpdatePopup(key, lambda val, pop, target=key: self.sv(target, val, pop), input_filter=flt, initial_text=init_v).open()
            
    def on_enter(self):
        self.scroll.scroll_y = 1
        dt = MarioData
        self.temp = {k: dt['PRs'].get(k, 0) for k in ["Bench Press", "Deadlift", "Squat"]}
        self.temp["Bodyweight"] = dt['Stats'].get('Bodyweight', 0)
        self.temp["Age"] = int(dt['Stats'].get('Age', 27))
        self.temp["Resting HR"] = int(dt['Stats'].get('Resting HR', 60))
        self.refresh_labels()
        
    def refresh_labels(self):
        unit = get_unit()
        for k, v in self.temp.items(): 
            if k in ["Bench Press", "Deadlift", "Squat", "Bodyweight"]:
                self.lbls[k].text = f"{k}: {fmt_w(to_display_val(v))} {unit}"
            else:
                self.lbls[k].text = f"{k}: {int(v)}"
            
    def sv(self, target_key, v, p):
        if not v.strip():
            p.show_error("Please enter a value.")
            return
        try:
            if target_key == "Age":
                age_val = int(v)
                rhr_cur = int(self.temp.get("Resting HR", 60))
                if age_val < 10 or age_val > 110:
                    p.show_error("Age must be between 10 and 110.")
                    return
                if 220 - age_val <= rhr_cur:
                    p.show_error(f"Max HR must exceed Resting HR ({rhr_cur}).")
                    return
                self.temp["Age"] = age_val
            elif target_key == "Resting HR":
                rhr_val = int(v)
                age_cur = int(self.temp.get("Age", 27))
                if rhr_val < 30 or rhr_val > 120:
                    p.show_error("Resting HR must be between 30 and 120.")
                    return
                if rhr_val >= 220 - age_cur:
                    p.show_error(f"Must be below Max HR ({220 - age_cur}).")
                    return
                self.temp["Resting HR"] = rhr_val
            else:
                val = float(v)
                if val <= 0 or not math.isfinite(val):
                    p.show_error("Value must be greater than 0.")
                    return
                max_v = get_max_bw_display() if target_key == "Bodyweight" else get_max_lift_display()
                if val > max_v:
                    p.show_error(f"Value cannot exceed {int(max_v)} {get_unit()}.")
                    return
                self.temp[target_key] = from_display_val(val)

            self.refresh_labels()
            p.dismiss()
        except ValueError: 
            p.show_error("Enter a valid number.")
        
    def confirm_save(self, i): 
        App.get_running_app().root.get_screen('menu').confirm_dialog("NEW USER", "WARNING:\nDelete all saved data?", self.do_save, is_warning=True)
        
    def do_save(self, p):
        p.dismiss()
        d = MarioData
        d["Stats"].update({
            "Bodyweight": self.temp["Bodyweight"], 
            "Age": int(self.temp["Age"]), 
            "Resting HR": int(self.temp["Resting HR"])
        })
        d["PRs"].update({k: self.temp[k] for k in ["Bench Press", "Deadlift", "Squat"]})
        
        b = self.temp["Bench Press"]
        dl = self.temp["Deadlift"]
        s = self.temp["Squat"]
        bw = self.temp["Bodyweight"]
        
        d["Accessory_Weights"].update({
            "Incline DB press": rnd_min(b*.28), "Lateral raises": rnd_min(b*.08), 
            "Tricep pushdowns": rnd_min(b*.21), "Skull crushers": rnd_min(b*.25), 
            "Back rows": rnd_min(dl*.43), "Lat pulldowns": rnd_min(dl*.38), 
            "Face pulls": rnd_min(dl*.13), "Hammer curls": rnd_min(dl*.10), 
            "RDLs": rnd_min(dl*.58), "Seated hamstring curl": rnd_min(s*.40), 
            "Hip thrust": rnd_min(s*1.0), "Bulgarian split squats": rnd_min(s*.18), 
            "Leg press": rnd_min(s*1.35), "Leg extensions": rnd_min(s*.50), 
            "Calf raises": rnd_min(s*.45),
            "Abduction": rnd_min(s * 0.30 + bw * 0.20), "Adduction": rnd_min(s * 0.30 + bw * 0.20),
            "Pull ups": 0, "Dips": 0, "Tib raises": rnd_min(s * 0.08 + bw * 0.05), "Ab crunches": 0,
            "Shrugs": rnd_min(dl * 0.4 + bw * 0.2), "Wrist curls": rnd_min(b * 0.15 + bw * 0.1),
            "Farmer carry": rnd_min(dl * 0.3 + bw * 0.4), "Step ups": rnd_min(s * 0.2 + bw * 0.2)
        })
        start_u = get_unit()
        start_bw = round(to_display_val(bw), 2)
        d["Bodyweight_Log"] = [{
            "date": datetime.date.today().isoformat(),
            "weight": start_bw,
            "unit": start_u
        }] if start_bw > 0 else []
        d["Pip_Progress"] = {}
        d["Timers"] = {"Cardio": {}}
        d["W5_Goals"] = {}
        d["W5_Random"] = {}
        d["Selections"] = {}
        d["Swaps"] = {}
        d["Notes"] = ""
        save_d()
        self.manager.get_screen('custom_sel').selected_exercises = []
        self.manager.get_screen('custom_work').custom_exercises = []
        self.manager.get_screen('day').refresh_buttons()
        setattr(self.manager, 'current', 'menu')


class PersonalNotes(BaseScreen):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.back_target = 'menu'
        self.content_area.clear_widgets()
        self.nav_bar.clear_widgets()
        
        l = Label(text="Use this screen to save personal notes regarding your exercises.", size_hint_y=None, halign='center', valign='middle')
        l.bind(width=lambda*x: l.setter('text_size')(l, (l.width, None)))
        l.bind(texture_size=lambda *x: l.setter('height')(l, l.texture_size[1] + dp(10)))
        self.content_area.add_widget(l)
        
        self.input = TextInput(multiline=True, font_size=TEXT_SIZE, size_hint_x=1, size_hint_y=1, use_bubble=True, use_handles=True)
        self.content_area.add_widget(self.input)
        
        self.nav_bar.add_widget(Button(text="Back", font_size=BTN_TEXT_SIZE, background_color=BLUE, on_release=self.sv))
        
    def on_enter(self): 
        self.input.text = MarioData.get('Notes', "")

    def go_back(self, i=None):
        self.sv(i)
        
    def sv(self, i): 
        MarioData['Notes'] = self.input.text
        save_d()
        self.manager.current = getattr(self, 'back_target', 'menu')


class MarioApp(App):
    def build(self):
        load_d()
        if not (CORRUPT_FLAG or IO_ERROR_FLAG):
            self.sanitize_data()
        sm = ScreenManager()
        Window.bind(on_keyboard=self.android_back)
        
        screens = [
            Menu(name='menu'), DaySel(name='day'), WorkView(name='work'), 
            WarmupView(name='warm'), FullPlan(name='plan'), UpdateWeightsMenu(name='u_menu'),
            UpdatePR(name='u_pr'), UpdateCats(name='u_cat'), UpdateMuscleGroup(name='u_mg'), 
            UpdateList(name='u_lst'), NewUser(name='new'), PersonalNotes(name='notes'),
            CustomSel(name='custom_sel'), CustomWorkView(name='custom_work'),
            BodyweightMonitor(name='bw_monitor')
        ]
        
        for s in screens: 
            sm.add_widget(s)
            
        return sm

    def _flush_notes(self):
        if self.root and self.root.current == 'notes':
            notes_screen = self.root.get_screen('notes')
            if hasattr(notes_screen, 'input'):
                MarioData['Notes'] = notes_screen.input.text
                save_d()

    def on_pause(self):
        self._flush_notes()
        return True

    def on_stop(self):
        self._flush_notes()

    def on_resume(self):
        if self.root:
            curr = self.root.current
            screen = self.root.get_screen(curr)
            if hasattr(screen, 'on_enter'):
                screen.on_enter()

    def on_start(self):
        if CORRUPT_FLAG or IO_ERROR_FLAG: 
            title = "CORRUPT DATA DETECTED" if CORRUPT_FLAG else "DATA LOAD ERROR"
            msg = (
                "CORRUPT DATA DETECTED:\n\nYour data file is corrupted. A backup (.bak) was attempted and the app will reset to default values."
                if CORRUPT_FLAG
                else "DATA LOAD ERROR:\n\nUnable to read your saved data file. Loaded default values without overwriting your file."
            )
            p = Popup(title=title, size_hint=(0.9, 0.45), auto_dismiss=False)
            c = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
            
            l = Label(text=msg, color=RED, halign='center', valign='middle')
            l.bind(size=l.setter('text_size'))
            c.add_widget(l)

            def on_ok(instance):
                if CORRUPT_FLAG:
                    data_path = get_data_file()
                    if os.path.exists(data_path):
                        try:
                            shutil.copy2(data_path, data_path + ".bak")
                        except Exception:
                            traceback.print_exc()
                    save_d()
                p.dismiss()
            
            c.add_widget(Button(text="OK", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(50), on_release=on_ok))
            p.content = c
            p.open()

    def sanitize_data(self):
        if "Pip_Progress" not in MarioData or not isinstance(MarioData["Pip_Progress"], dict):
            return
        valid_keys = set()
        weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        for w in range(1, 5):
            for d in weekdays:
                ml = {"Monday": "Deadlift", "Wednesday": "Bench Press", "Friday": "Squat"}.get(d)
                if ml:
                    valid_keys.add(f"Warmup_{w}_{d}_{ml}")
                    valid_keys.add(f"{w}_{d}_{ml}_Str")
                    valid_keys.add(f"{w}_{d}_{ml}_Vol")
                acc, _ = get_day_accessories(w, d)
                for ex in acc.values():
                    if ex == "Abduction & adduction":
                        valid_keys.add(f"{w}_{d}_Abduction")
                        valid_keys.add(f"{w}_{d}_Adduction")
                    else:
                        valid_keys.add(f"{w}_{d}_{ex}")

        for d in ["Monday", "Tuesday"]:
            for ex in MarioData.get("Selections", {}).get(f"5_{d}", []):
                if ex == "Abduction & adduction":
                    valid_keys.add(f"5_{d}_Abduction")
                    valid_keys.add(f"5_{d}_Adduction")
                else:
                    valid_keys.add(f"5_{d}_{ex}")

        for d, ml in [("Wednesday", "Deadlift"), ("Thursday", "Bench Press"), ("Friday", "Squat")]:
            valid_keys.add(f"Warmup_5_{d}_{ml}")
            valid_keys.add(f"5_{d}_{ml}_PR")
            if d == "Thursday" and ml == "Bench Press":
                valid_keys.add("Warmup_5_Thursday_Bench Press_Opt")
            for ex in MarioData.get("W5_Random", {}).get(d, []):
                if ex == "Abduction & adduction":
                    valid_keys.add(f"5_{d}_Abduction")
                    valid_keys.add(f"5_{d}_Adduction")
                else:
                    valid_keys.add(f"5_{d}_{ex}")

        for ml in ["Bench Press", "Deadlift", "Squat"]:
            valid_keys.add(f"Warmup_Custom_{ml}")
            for intensity in ["90", "70", "Vol"]:
                valid_keys.add(f"Custom_{ml}_{intensity}")

        for part in CATS.values():
            for ex_list in part.values():
                for ex in ex_list:
                    if ex == "Abduction & adduction":
                        valid_keys.add("Custom_Abduction")
                        valid_keys.add("Custom_Adduction")
                    else:
                        valid_keys.add(f"Custom_{ex}")

        keys_to_remove = [k for k in MarioData["Pip_Progress"] if k not in valid_keys]
        if keys_to_remove:
            for k in keys_to_remove:
                del MarioData["Pip_Progress"][k]
            save_d()

    def android_back(self, window, key, *args):
        if key == 27: 
            curr = self.root.current
            if curr == 'menu': 
                return False 
            screen = self.root.get_screen(curr)
            if hasattr(screen, 'safe_exit'): 
                screen.safe_exit()
            elif hasattr(screen, 'go_back'): 
                screen.go_back(None)
            return True
        return False


if __name__ == '__main__':
    try: 
        MarioApp().run()
    except Exception:
        err = traceback.format_exc()
        print(err)
        class CrashReportApp(App):
            def build(self):
                layout = BoxLayout(
                    orientation='vertical',
                    padding=[dp(20), max(dp(20), get_top_padding()), dp(20), max(dp(20), get_bottom_padding())],
                    spacing=dp(10)
                )
                layout.add_widget(Label(text="CRASH DETECTED:", color=(1, 0, 0, 1), font_size='24sp', size_hint_y=None, height=dp(50)))
                scroll = ScrollView()
                err_label = Label(text=err, color=(1, 1, 1, 1), size_hint_y=None)
                err_label.bind(texture_size=lambda instance, value: setattr(instance, 'height', value[1]))
                err_label.bind(width=lambda instance, value: setattr(instance, 'text_size', (value, None)))
                scroll.add_widget(err_label)
                layout.add_widget(scroll)
                layout.add_widget(Button(text="CLOSE", font_size=BTN_TEXT_SIZE, size_hint_y=None, height=dp(80), on_release=lambda x: self.stop()))
                return layout
        CrashReportApp().run()
