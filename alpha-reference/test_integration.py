import json
from sandhi_cli.db import init_db, save_chart, get_chart, save_queue_item, get_queue_items_for_chart
from sandhi_cli.scheduler import find_event_date, calculate_send_date

def run_integration_test():
    print("--- INTEGRATION TEST START (Using Existing Data) ---")
    init_db()
    
    # 1. Use Existing Chart
    chart_id = 1
    chart_row = get_chart(chart_id)
    if not chart_row:
        print("❌ Chart ID 1 not found. Please create a chart in the CLI first.")
        return
        
    chart_data = json.loads(chart_row['birth_data'])
    print(f"✅ Using chart '{chart_row['name']}' with ID {chart_id}")

    # 2. Define a Queue Item
    print("\n[2/4] Defining message queue item (Jupiter transit 10th house)...")
    queue_data = {
        'chart_id': chart_id,
        'planet': 'Jupiter',
        'operator': 'transit',
        'target_type': 'house',
        'target_value': '10',
        'house_offset': None,
        't_offset_value': 1,
        't_offset_unit': 'days',
        'template_name': 'Good Omen'
    }

    # 3. Run Scheduler
    print("\n[3/4] Running scheduler...")
    event_date = find_event_date(chart_data, queue_data)
    
    if event_date:
        send_date = calculate_send_date(event_date, 1, 'days')
        print(f"✅ Found next event: {event_date.strftime('%Y-%m-%d')}")
        print(f"✅ Calculated send date: {send_date.strftime('%Y-%m-%d')}")
        queue_data['send_date'] = send_date.strftime("%Y-%m-%d")
    else:
        print("❌ Could not find event date in next 10 years.")
        return

    # 4. Save and Verify
    print("\n[4/4] Saving to DB and verifying...")
    queue_data['message_text'] = f"Automated test message for {event_date}"
    item_id = save_queue_item(queue_data)
    
    items = get_queue_items_for_chart(chart_id)
    # Check if the most recent item has our template
    if any(i['template_name'] == 'Good Omen' for i in items):
        print(f"✅ Integration Test Passed! Queue ID: {item_id}")
    else:
        print("❌ Verification failed. Fields missing in DB.")

if __name__ == "__main__":
    run_integration_test()