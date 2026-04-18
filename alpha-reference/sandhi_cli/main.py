import sys
import json
import traceback
from datetime import datetime
from .chart import calculate_chart_data, dms
from .db import (
    init_db, save_chart, list_charts, get_chart, 
    save_queue_item, get_queue_items_for_chart, 
    list_all_queue_items, get_queue_item_detailed,
    clear_message_queue, save_routine, list_routines, get_routine
)
from .config import CONFIG
from .scheduler import find_event_date, calculate_send_date

# Message Templates for demonstration
TEMPLATES = {
    "Good Omen": "The stars align in your favor! A period of auspicious growth and positive energy begins as {event}. Stay open to new opportunities.",
    "Bad Omen": "Caution is advised. As {event}, the planetary configuration suggests temporary obstacles. Remain patient and avoid major risks.",
    "Marriage": "A significant union is highlighted. The transit of {event} brings themes of partnership and deep commitment to the forefront. Harmony prevails.",
    "Business": "Strategic moves are favored! {event} signals a potent time for commercial ventures, negotiations, and establishing long-term stability."
}

PLANETS_LIST = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Rahu", "Ketu"]
SIGNS_LIST = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]

def clear_screen():
    print("\033c", end="")

def print_header():
    print("""
      ::::::::      :::     ::::    ::: :::::::::  :::    ::: ::::::::::: 
    :+:    :+:   :+: :+:   :+:+:   :+: :+:    :+: :+:    :+:     :+:      
   +:+         +:+   +:+  :+:+:+  +:+ +:+    +:+ +:+    +:+     +:+       
  +#++:++#++ +#++:++#++: +#+ +:+ +#+ +#+    +:+ +#++:++#++     +#+        
        +#+ +#+     +#+ +#+  +#+#+# +#+    +#+ +#+    +#+     +#+         
#+#    #+# #+#     #+# #+#   #+#+# #+#    #+# #+#    #+#     #+#          
########  ###     ### ###    #### #########  ###    ### ###########       
    """)
    print(":::::: SANDHI CLI ::::::")
    print("Vedic Astrology & Message Queue Tool")
    print(f"Mode: {CONFIG['zodiac'].title()} | Ayanamsa: {CONFIG['ayanamsa'].title()}")
    print("------------------------------------")

def print_section(title):
    print(f"\n--- {title.upper()} ---")

def input_required(prompt):
    while True:
        val = input(prompt).strip()
        if val: return val
        print("Value is required.")

def validate_date(date_str):
    try:
        datetime.strptime(date_str, "%d/%m/%Y")
        return True
    except ValueError:
        return False

def validate_time(time_str):
    try:
        datetime.strptime(time_str, "%H:%M")
        return True
    except ValueError:
        return False

def create_chart_flow():
    """Handles the user workflow for generating a new natal chart."""
    print_section("Create New Chart")
    try:
        name = input_required("Name: ")
        
        while True:
            dob = input_required("Date of Birth (DD/MM/YYYY): ")
            if validate_date(dob): break
            print("Invalid date format (DD/MM/YYYY).")

        while True:
            time = input_required("Time of Birth (HH:MM) [24h]: ")
            if validate_time(time): break
            print("Invalid time format (HH:MM).")

        city, country = input_required("City: "), input_required("Country: ")
        
        print("\nCalculating...")
        chart_data = calculate_chart_data(name, dob, time, city, country)
        save_chart(chart_data)
        
        print(f"\n✅ Chart saved!")
        print_chart_summary(chart_data)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
    
    input("\nPress Enter to continue...")

def print_chart_summary(chart_data):
    """Prints a standard summary of the natal chart."""
    asc = chart_data['ascendant']
    print(f"\nAscendant: {dms(asc['longitude'])} ({asc['sign']})")
    print("\nPlanetary Positions (Whole Sign Houses):")
    print(f"{ 'Planet':<10} {'Sign':<12} {'House':<8} {'Retro':<6} {'Longitude'}")
    print("------------------------------------")
    
    for p_name, p_data in chart_data['planetary_positions'].items():
        retro = "R" if p_data['retrograde'] else "D"
        print(f"{p_name:<10} {p_data['sign']:<12} {p_data['house']:<8} {retro:<6} {dms(p_data['longitude'])}")

def list_charts_flow():
    print_section("Saved Charts")
    charts = list_charts()
    if not charts:
        print("No charts found.")
    else:
        print(f"{ 'ID':<5} {'Name':<20} {'Created At'}")
        print("------------------------------------")
        for row in charts:
            print(f"{row['id']:<5} {row['name']:<20} {row['created_at']}")
    input("\nPress Enter to continue...")

def view_chart_flow():
    """Multi-page display of chart details and associated messages."""
    print_section("View Chart Details")
    try:
        chart_id = input("Enter Chart ID to view: ")
        chart = get_chart(chart_id)
        if not chart:
            print("\nChart not found.")
            input("Press Enter...")
            return
        
        data = json.loads(chart['birth_data'])
        
        # PAGE 1
        clear_screen()
        print_header()
        print(f"CLIENT: {chart['name']} | PAGE 1: GENERAL SUMMARY")
        print_chart_summary(data)
        input("\n[Press ENTER for Page 2: Expanded Details]")

        # PAGE 2
        clear_screen()
        print_header()
        print(f"CLIENT: {chart['name']} | PAGE 2: EXPANDED DETAILS")
        print("--------------------------------------------------------------------------------")
        print(f"{ 'Planet':<10} {'Sign':<12} {'House':<8} {'Retro':<6} {'Longitude':<15} {'Speed'}")
        print("--------------------------------------------------------------------------------")
        for p_name, p_data in data['planetary_positions'].items():
            retro = "R" if p_data['retrograde'] else "D"
            print(f"{p_name:<10} {p_data['sign']:<12} {p_data['house']:<8} {retro:<6} {dms(p_data['longitude']):<15} {p_data['speed']:.4f}")
        input("\n[Press ENTER for Page 3: Queued Messages]")

        # PAGE 3
        clear_screen()
        print_header()
        print(f"CLIENT: {chart['name']} | PAGE 3: QUEUED MESSAGES")
        print("--------------------------------------------------")
        queue_items = get_queue_items_for_chart(chart_id)
        if not queue_items:
            print("No messages queued.")
        else:
            for item in queue_items:
                print_queue_item_short(item)
        
    except Exception as e:
        print(f"Error viewing chart: {e}")
    input("\nPress Enter to return...")

def view_all_queued_messages_flow():
    """Displays all messages currently in the system queue."""
    try:
        clear_screen()
        print_header()
        print("ALL QUEUED MESSAGES")
        print("------------------------------------")
        items = list_all_queue_items()
        if not items:
            print("No messages found.")
            input("\nPress Enter to return...")
            return

        for i, item in enumerate(items, 1):
            print(f"{i}. [{item['client_name']}] {format_event_description(item)}")

        idx_str = input("\nSelect Index for full details (or Enter to back): ")
        if idx_str:
            idx = int(idx_str) - 1
            if 0 <= idx < len(items):
                print_queue_item_full(items[idx])
            else:
                print("Invalid index.")

    except Exception as e:
        print(f"Error: {e}")
    input("\nPress Enter to return...")

def format_event_description(item):
    """Translates database record into a human-readable event string."""
    planet, operator = item['planet'], item['operator']
    target_type, target_value = item.get('target_type'), item.get('target_value')
    house_offset = item.get('house_offset')
    
    desc = f"{planet} {operator}"
    if operator == "transit":
        if target_type == "sign": desc = f"{planet} transiting {target_value}"
        elif target_type == "house": desc = f"{planet} transiting {target_value}th house"
        elif target_type == "planet":
            if house_offset: desc = f"{planet} transiting {target_value}'s {house_offset}th house from"
            else: desc = f"{planet} transiting {target_value}"
    elif operator == "conjunction": desc = f"{planet} conjunct natal {target_value}"
    elif operator == "retrograde": desc = f"{planet} retrograde"
    elif operator == "natal_return": desc = f"{planet} natal return"
    return desc

def print_queue_item_short(item):
    desc = format_event_description(item)
    t_val, t_unit = item['t_offset_value'], item['t_offset_unit']
    offset = "at event" if t_val == 0 else f"{abs(t_val)} {t_unit} {'after' if t_val > 0 else 'before'}"
    print(f"- {desc} ({offset})")

def print_queue_item_full(item):
    clear_screen()
    print("="*40 + "\nQUEUED MESSAGE DETAILS\n" + "="*40)
    print(f"  Client: {item['client_name']}")
    print(f"  Event: {format_event_description(item)}")
    print(f"  Send Date: {item.get('send_date')}")
    print(f"  Template: {item.get('template_name')}")
    print(f"  Message: \"{item.get('message_text')}\" ")
    print(f"  Status: {item['status']}")
    print("="*40)

def message_queue_flow():
    """Workflow to define a moving transit condition and associate a message."""
    print_section("Message Queue Setup")
    try:
        charts = list_charts()
        if not charts:
            print("No clients found."); input("\nPress Enter..."); return

        # Selection logic
        print("\nSelect Client:")
        for row in charts: print(f"{row['id']}. {row['name']}")
        chart_id = int(input_required("\nEnter Client ID: "))
        chart_row = get_chart(chart_id)
        if not chart_row: print("Invalid ID."); input("\nPress Enter..."); return
        chart_data = json.loads(chart_row['birth_data'])

        print("\nSelect Transit Planet:")
        for i, p in enumerate(PLANETS_LIST, 1): print(f"{i}. {p}")
        planet = PLANETS_LIST[int(input_required("\nSelect Planet (number): ")) - 1]

        operators = ["Transit", "Conjunction", "Retrograde", "Natal Return"]
        print("\nSelect Operator:")
        for i, op in enumerate(operators, 1): print(f"{i}. {op}")
        operator = operators[int(input_required("\nSelect Operator (number): ")) - 1].lower().replace(" ", "_")

        target_type = target_value = house_offset = None
        if operator == "transit":
            print("\nSelect Target Type:")
            print("1. Sign")
            print("2. House (Absolute)")
            print("3. Planet (Relative)")
            tt_choice = input_required("\nSelect Target (number): ")
            if tt_choice == '1':
                target_type = 'sign'
                print()
                for i, s in enumerate(SIGNS_LIST, 1): print(f"{i}. {s}")
                target_value = SIGNS_LIST[int(input_required("\nSelect Sign: ")) - 1]
            elif tt_choice == '2':
                target_type = 'house'
                target_value = input_required("\nEnter House Number (1-12): ")
            elif tt_choice == '3':
                target_type = 'planet'
                print()
                for i, p in enumerate(PLANETS_LIST, 1): print(f"{i}. {p}")
                target_value = PLANETS_LIST[int(input_required("\nSelect Planet: ")) - 1]
                if input("\nApply House Offset? (y/n): ").lower() == 'y':
                    house_offset = int(input_required("Enter House Offset (e.g. 4 for 4th from): "))
        elif operator == "conjunction":
            target_type = 'planet'
            print()
            for i, p in enumerate(PLANETS_LIST, 1): print(f"{i}. {p}")
            target_value = PLANETS_LIST[int(input_required("\nSelect Planet: ")) - 1]

        t_val = int(input_required("\nOffset Value (signed integer): "))
        print("\nSelect Unit: 1. Days, 2. Months, 3. Years")
        t_unit = { '1': 'days', '2': 'months', '3': 'years' }[input_required("Select (number): ")]

        print("\nSelect Message Template:")
        t_keys = list(TEMPLATES.keys())
        for i, t in enumerate(t_keys, 1): print(f"{i}. {t}")
        template_name = t_keys[int(input_required("\nSelect Template: ")) - 1]

        # Calculation and persistence
        print("\n[SCHEDULER] Calculating event date...")
        queue_data = {
            'chart_id': chart_id, 'planet': planet, 'operator': operator, 
            'target_type': target_type, 'target_value': target_value, 
            'house_offset': house_offset, 't_offset_value': t_val, 
            't_offset_unit': t_unit, 'template_name': template_name
        }
        event_date = find_event_date(chart_data, queue_data)
        send_date = calculate_send_date(event_date, t_val, t_unit)
        
        event_desc = format_event_description(queue_data)
        message_text = TEMPLATES[template_name].format(event=event_desc)
        queue_data.update({
            'message_text': message_text,
            'send_date': send_date.strftime("%Y-%m-%d") if send_date else "Never"
        })

        save_queue_item(queue_data)
        
        # Confirmation display
        delta = (send_date - datetime.now()).days if send_date else 0
        print(f"\n✅ Created: {event_desc}")
        print(f"   Send Date: {queue_data['send_date']} (In {delta} days)")
        print(f"   Template: {template_name}")

    except Exception as e: print(f"\n[ERROR] {e}")
    input("\nPress Enter to return...")

def clear_queue_flow():
    print_section("Clear Message Queue")
    if input("Delete ALL queued messages? (y/n): ").lower() == 'y':
        print(f"\n✅ Deleted {clear_message_queue()} messages.")
    else:
        print("\nOperation cancelled.")
    input("\nPress Enter...")

def routines_menu_flow():
    """Menu for managing reusable astrological routines."""
    while True:
        try:
            clear_screen()
            print_header()
            print("ROUTINES MANAGEMENT")
            print("------------------------------------")
            print("1. New Routine (Save logic)")
            print("2. Saved Routines (Apply to client)")
            print("3. Back to Main Menu")
            
            choice = input("\nSelect: ")
            if choice == '1':
                create_routine_flow()
            elif choice == '2':
                list_saved_routines_flow()
            elif choice == '3':
                break
            else:
                print("\nInvalid option.")
                input("Press Enter...")
        except Exception as e:
            print(f"\n[ERROR] {e}")
            input("Press Enter...")

def create_routine_flow():
    """Saves astrological logic as a reusable routine."""
    print_section("Create New Routine")
    try:
        routine_name = input_required("Routine Name (e.g. Jupiter Career Boost): ")

        print("\nSelect Transit Planet:")
        for i, p in enumerate(PLANETS_LIST, 1): print(f"{i}. {p}")
        planet = PLANETS_LIST[int(input_required("\nSelect Planet (number): ")) - 1]

        operators = ["Transit", "Conjunction", "Retrograde", "Natal Return"]
        print("\nSelect Operator:")
        for i, op in enumerate(operators, 1): print(f"{i}. {op}")
        operator = operators[int(input_required("\nSelect Operator (number): ")) - 1].lower().replace(" ", "_")

        target_type = target_value = house_offset = None
        if operator == "transit":
            print("\nSelect Target Type:")
            print("1. Sign")
            print("2. House (Absolute)")
            print("3. Planet (Relative)")
            tt_choice = input_required("\nSelect Target (number): ")
            if tt_choice == '1':
                target_type = 'sign'
                print()
                for i, s in enumerate(SIGNS_LIST, 1): print(f"{i}. {s}")
                target_value = SIGNS_LIST[int(input_required("\nSelect Sign: ")) - 1]
            elif tt_choice == '2':
                target_type = 'house'
                target_value = input_required("\nEnter House Number (1-12): ")
            elif tt_choice == '3':
                target_type = 'planet'
                print()
                for i, p in enumerate(PLANETS_LIST, 1): print(f"{i}. {p}")
                target_value = PLANETS_LIST[int(input_required("\nSelect Planet: ")) - 1]
                if input("\nApply House Offset? (y/n): ").lower() == 'y':
                    house_offset = int(input_required("Enter House Offset: "))
        elif operator == "conjunction":
            target_type = 'planet'
            print()
            for i, p in enumerate(PLANETS_LIST, 1): print(f"{i}. {p}")
            target_value = PLANETS_LIST[int(input_required("\nSelect Planet: ")) - 1]

        t_val = int(input_required("\nOffset Value (signed integer): "))
        print("\nSelect Unit: 1. Days, 2. Months, 3. Years")
        t_unit = { '1': 'days', '2': 'months', '3': 'years' }[input_required("Select (number): ")]

        print("\nSelect Default Message Template:")
        t_keys = list(TEMPLATES.keys())
        for i, t in enumerate(t_keys, 1): print(f"{i}. {t}")
        template_name = t_keys[int(input_required("\nSelect Template: ")) - 1]

        routine_data = {
            'name': routine_name, 'planet': planet, 'operator': operator, 
            'target_type': target_type, 'target_value': target_value, 
            'house_offset': house_offset, 't_offset_value': t_val, 
            't_offset_unit': t_unit, 'template_name': template_name
        }

        save_routine(routine_data)
        print(f"\n✅ Routine '{routine_name}' saved successfully!")

    except Exception as e:
        print(f"\n[ERROR] {e}")
    input("\nPress Enter to continue...")

def list_saved_routines_flow():
    """Lists saved routines and allows applying them to a selected user."""
    print_section("Saved Routines")
    routines = list_routines()
    if not routines:
        print("No saved routines found.")
        input("\nPress Enter..."); return

    for i, r in enumerate(routines, 1):
        logic_desc = format_event_description(r)
        print(f"{i}. {r['name']} ({logic_desc})")

    idx_str = input("\nSelect Routine to apply (or Enter to back): ")
    if not idx_str: return
    
    try:
        routine = routines[int(idx_str) - 1]

        # Now select user
        charts = list_charts()
        print("\nSelect Client to apply routine to:")
        for row in charts: print(f"{row['id']}. {row['name']}")
        chart_id = int(input_required("\nEnter Client ID: "))
        chart_row = get_chart(chart_id)
        if not chart_row:
            print("\nInvalid Client ID."); input("Press Enter..."); return
        
        chart_data = json.loads(chart_row['birth_data'])
        client_name = chart_row['name']

        # Apply the logic (Calculate Dates)
        print("\n[SCHEDULER] Applying routine logic...")
        event_date = find_event_date(chart_data, routine)
        send_date = calculate_send_date(event_date, routine['t_offset_value'], routine['t_offset_unit'])
        
        event_desc = format_event_description(routine)
        message_text = TEMPLATES[routine['template_name']].format(event=event_desc)
        
        queue_data = {
            'chart_id': chart_id,
            'planet': routine['planet'],
            'operator': routine['operator'],
            'target_type': routine['target_type'],
            'target_value': routine['target_value'],
            'house_offset': routine['house_offset'],
            't_offset_value': routine['t_offset_value'],
            't_offset_unit': routine['t_offset_unit'],
            'template_name': routine['template_name'],
            'message_text': message_text,
            'send_date': send_date.strftime("%Y-%m-%d") if send_date else "Never"
        }

        save_queue_item(queue_data)
        
        delta = (send_date - datetime.now()).days if send_date else 0
        print(f"\n✅ Success! Routine '{routine['name']}' applied to {client_name}.")
        print(f"   Message scheduled for: {queue_data['send_date']} (In {delta} days)")
    except (ValueError, IndexError):
        print("\nInvalid selection.")
    
    input("\nPress Enter to continue...")

def main_menu():
    while True:
        try:
            clear_screen()
            print_header()
            print("1. Create Chart")
            print("2. List Charts")
            print("3. View Details")
            print("4. Queue Message")
            print("5. View Queue")
            print("6. Clear Queue")
            print("7. Routines (New/Saved)")
            print("8. Exit")
            
            c = input("\nSelect: ")
            if c == '1': create_chart_flow()
            elif c == '2': list_charts_flow()
            elif c == '3': view_chart_flow()
            elif c == '4': message_queue_flow()
            elif c == '5': view_all_queued_messages_flow()
            elif c == '6': clear_queue_flow()
            elif c == '7': routines_menu_flow()
            elif c == '8': sys.exit(0)
            else:
                print("\nInvalid option.")
                input("Press Enter...")
        except Exception as e:
            print(f"\n[ERROR] {e}")
            input("Press Enter...")

def main():
    init_db()
    main_menu()

if __name__ == "__main__":
    main()
