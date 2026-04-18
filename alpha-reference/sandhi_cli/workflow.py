"""
Sandhi Workflow Integration
Bridges astrological calculations (scheduler.py) with queue persistence.
"""

import json
from typing import Dict, Optional, Any
from datetime import datetime
from .scheduler import find_event_dates, calculate_send_date, find_event_date
from .chart import calculate_chart_data
from .db import get_db


class WorkflowError(Exception):
    """Custom error for workflow operations."""
    pass


def _get_chart_for_client(client_data: Dict) -> Dict:
    """
    Helper to get or calculate chart data for a client.
    """
    client_id = client_data.get('id')
    chart_data = None
    
    # 1. Try to load from profile JSON
    try:
        profile = json.loads(client_data.get('profile', '{}'))
        chart_data = profile.get('birth_data')
    except:
        profile = {}

    # 2. Try to load from charts table if chart_id exists
    if not chart_data and client_data.get('chart_id'):
        conn = get_db()
        try:
            c = conn.cursor()
            c.execute("SELECT birth_data FROM charts WHERE id = ?", (client_data['chart_id'],))
            crow = c.fetchone()
            if crow:
                chart_data = json.loads(crow['birth_data'])
        finally:
            conn.close()

    # 3. Calculate on the fly if birth data is present in profile
    if not chart_data:
        birth_date = profile.get('birthDate') or client_data.get('birthDate')
        birth_time = profile.get('birthTime') or client_data.get('birthTime')
        birth_place = profile.get('birthPlace') or client_data.get('birthPlace')

        if birth_date and birth_time and birth_place:
            try:
                # Convert birthDate (YYYY-MM-DD) to DD/MM/YYYY
                bd_dt = datetime.strptime(birth_date, "%Y-%m-%d")
                dob_formatted = bd_dt.strftime("%d/%m/%Y")
                
                # Parse birth_place (e.g., "Canberra ACT" or "Sydney, Australia")
                place_parts = birth_place.split(",")
                city = place_parts[0].strip()
                country = place_parts[1].strip() if len(place_parts) > 1 else "Australia"
                
                # Add "Australia" to common Australian state suffixes if country is missing
                au_states = ["ACT", "NSW", "VIC", "QLD", "SA", "WA", "TAS", "NT"]
                if any(city.endswith(state) for state in au_states) and len(place_parts) == 1:
                    country = "Australia"
                    for state in au_states:
                        if city.endswith(state):
                            city = city.replace(state, "").strip()

                chart_data = calculate_chart_data(
                    client_data.get('name', 'Unknown'),
                    dob_formatted,
                    birth_time,
                    city,
                    country
                )
                
                # Optional: Save back to DB for future use
                # For now, just return it.
            except Exception as e:
                raise WorkflowError(f"Failed to calculate chart for client {client_id}: {e}")
        else:
            raise WorkflowError(f"Insufficient birth data for client {client_id} to calculate chart")
            
    return chart_data


def enqueue_for_client(
    client_id: int,
    events: list,
    user_id: Optional[str] = None,
    metadata: Optional[Dict] = None
) -> Dict[str, Any]:
    """
    Main workflow to enqueue messages for a client across multiple events.
    """
    
    # Import here to avoid circular dependency
    from . import queue
    
    # Fetch client
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM clients WHERE id = ?", (client_id,))
        row = c.fetchone()
        if not row:
            raise WorkflowError(f"Client {client_id} not found")
        
        client_data = dict(row)
    finally:
        conn.close()
    
    # Get or calculate chart data
    chart_data = _get_chart_for_client(client_data)
    
    # Process each event configuration
    results = []
    message_ids = []
    
    for event_config in events:
        try:
            # Map frontend field names to backend names
            mapped_event = {
                'planet': event_config.get('planet'),
                'operator': event_config.get('operator'),
                'target_type': event_config.get('targetType'),
                'target_value': event_config.get('target'),
                'house_offset': event_config.get('houseOffset'),
                't_offset_value': event_config.get('tOffsetValue'),
                't_offset_unit': event_config.get('tOffsetUnit'),
            }
            
            # Validate required fields
            if not mapped_event['planet']:
                raise WorkflowError("Missing planet")
            if not mapped_event['operator']:
                raise WorkflowError("Missing operator")
            
            # Use pre-calculated dates from preview if provided, otherwise calculate
            if event_config.get('eventDate'):
                event_date = datetime.fromisoformat(event_config['eventDate'])
            else:
                event_date = find_event_date(chart_data, mapped_event)
                if not event_date:
                    raise WorkflowError(f"Could not find event date for {mapped_event['planet']} {mapped_event['operator']}")

            if event_config.get('scheduledFor'):
                send_date = datetime.fromisoformat(event_config['scheduledFor'])
            else:
                send_date = calculate_send_date(
                    event_date,
                    mapped_event['t_offset_value'] or 0,
                    mapped_event['t_offset_unit'] or 'days'
                )
            
            # Build message content
            template_id = event_config.get('templateId', 'custom-1')
            event_desc = _format_event_description(mapped_event)
            subject = f"Astrological Update: {event_desc}"
            body = _template_body(template_id, event_desc)
            
            # Create queue entry
            msg_id = queue.create_message(
                client_id=client_id,
                user_id=user_id,
                subject=subject,
                body=body,
                template_id=template_id,
                scheduled_for=send_date.isoformat() if send_date else None,
                timezone=event_config.get('timezone'),
                priority=event_config.get('priority', 10),
                planet=mapped_event['planet'],
                operator=mapped_event['operator'],
                target_type=mapped_event['target_type'],
                target_value=mapped_event['target_value'],
                house_offset=mapped_event['house_offset'],
                t_offset_value=mapped_event['t_offset_value'],
                t_offset_unit=mapped_event['t_offset_unit'],
                event_date=event_date.isoformat(),
                metadata={
                    'source': 'comms-ui',
                    'jhoraChecked': metadata.get('jhoraChecked', False) if metadata else False,
                    'custom': metadata or {}
                }
            )
            
            message_ids.append(msg_id)
            results.append({
                'messageId': msg_id,
                'eventDescription': event_desc,
                'eventDate': event_date.isoformat(),
                'scheduledFor': send_date.isoformat() if send_date else "Never",
                'template': template_id,
                'error': None
            })
        
        except Exception as e:
            results.append({
                'messageId': None,
                'eventDescription': event_config.get('planet', 'Unknown'),
                'template': event_config.get('templateId', 'unknown'),
                'error': str(e)
            })
    
    return {
        'status': 'success',
        'clientId': client_id,
        'eventCount': len(events),
        'messageCount': len(message_ids),
        'messageIds': message_ids,
        'messages': results
    }


def preview_for_client(
    client_id: int,
    events: list,
    metadata: Optional[Dict] = None,
    duration_days: int = 365,
    start_date: Optional[datetime] = None
) -> list:
    """
    Generate previews of messages for a client across multiple events.
    Finds all occurrences within the specified duration.
    Does NOT create queue entries.
    """
    
    # Fetch client
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("SELECT * FROM clients WHERE id = ?", (client_id,))
        row = c.fetchone()
        if not row:
            raise WorkflowError(f"Client {client_id} not found")
        
        client_data = dict(row)
        client_name = client_data.get('name', 'Unknown')
    finally:
        conn.close()
    
    # Get or calculate chart data
    try:
        chart_data = _get_chart_for_client(client_data)
    except Exception as e:
        print(f"[PREVIEW ERR] Chart calc failed for {client_id}: {e}")
        return []
    
    # Process each event configuration
    previews = []
    
    for event_config in events:
        try:
            # Map frontend field names to backend names
            mapped_event = {
                'planet': event_config.get('planet'),
                'operator': event_config.get('operator'),
                'target_type': event_config.get('targetType'),
                'target_value': event_config.get('target'),
                'house_offset': event_config.get('houseOffset'),
                't_offset_value': event_config.get('tOffsetValue'),
                't_offset_unit': event_config.get('tOffsetUnit'),
            }
            
            # Calculate ALL event dates using scheduler within the duration
            event_dates = find_event_dates(chart_data, mapped_event, duration_days=duration_days, start_date=start_date)
            
            for event_date in event_dates:
                # Calculate send date (apply offset)
                send_date = calculate_send_date(
                    event_date,
                    mapped_event['t_offset_value'] or 0,
                    mapped_event['t_offset_unit'] or 'days'
                )
                
                # Build message content
                template_id = event_config.get('templateId', 'custom-1')
                event_desc = _format_event_description(mapped_event)
                subject = f"Astrological Update: {event_desc}"
                body = _template_body(template_id, event_desc)
                
                previews.append({
                    'clientId': client_id,
                    'clientName': client_name,
                    'eventDescription': event_desc,
                    'eventDate': event_date.isoformat(),
                    'scheduledFor': send_date.isoformat() if send_date else "Never",
                    'subject': subject,
                    'body': body,
                    'templateId': template_id,
                    'eventConfig': event_config # Return original config for confirmation
                })
        
        except Exception as e:
            # Log error and continue
            print(f"[PREVIEW ERR] {e}")
            continue
    
    return previews



def _format_event_description(event: Dict) -> str:
    """
    Convert event config to human-readable string.
    Mirrors logic from CLI main.py format_event_description().
    """
    planet = event.get('planet', '?')
    operator = event.get('operator', '?')
    target_type = event.get('target_type')
    target_value = event.get('target_value')
    house_offset = event.get('house_offset')
    
    if operator == 'transit':
        if target_type == 'sign':
            return f"{planet} transiting {target_value}"
        elif target_type == 'house':
            return f"{planet} transiting {target_value}{_ordinal_suffix(int(target_value))} house"
        elif target_type == 'planet':
            if house_offset:
                return f"{planet} transiting {target_value}'s {_ordinal_suffix(house_offset)} house"
            else:
                return f"{planet} transiting {target_value}"
    elif operator == 'conjunction':
        if target_type == 'transit_planet':
            return f"{planet} conjunct transiting {target_value}"
        return f"{planet} conjunct natal {target_value}"
    elif operator == 'retrograde':
        return f"{planet} retrograde"
    elif operator in ['natal_return', 'return']:
        return f"{planet} natal return"
    
    return f"{planet} {operator}"


def _ordinal_suffix(num: int) -> str:
    """Convert number to ordinal (1 -> 1st, 2 -> 2nd, etc.)."""
    if num % 100 in (11, 12, 13):
        return f"{num}th"
    elif num % 10 == 1:
        return f"{num}st"
    elif num % 10 == 2:
        return f"{num}nd"
    elif num % 10 == 3:
        return f"{num}rd"
    else:
        return f"{num}th"


def _template_body(template_id: str, event_desc: str) -> str:
    """
    Generate message body from template.
    For now, simple interpolation; can be extended to fetch from DB.
    """
    
    templates = {
        'good-omen-1': "The stars align in your favor! A period of auspicious growth and positive energy begins as {event}. Stay open to new opportunities.",
        'bad-omen-1': "Caution is advised. As {event}, the planetary configuration suggests temporary obstacles. Remain patient and avoid major risks.",
        'marriage-1': "A significant union is highlighted. The transit of {event} brings themes of partnership and deep commitment to the forefront. Harmony prevails.",
        'business-1': "Strategic moves are favored! {event} signals a potent time for commercial ventures, negotiations, and establishing long-term stability.",
        'saturn-return-1': "Your Saturn Return is approaching. This transformative cycle invites deep reflection and renewal. {event}.",
        'transformation-1': "A powerful transformative phase is upon you. {event} marks significant inner and outer change.",
        'blocked-energy-1': "A temporary shift in energy. The configuration of {event} suggests a pause for reflection rather than action.",
        'sade-sati-1': "Sade Sati is in effect. As {event}, remain grounded and trust the long-term unfolding of your path.",
    }
    
    body = templates.get(template_id, "")
    if body:
        body = body.format(event=event_desc)
    else:
        body = f"Upcoming astrological event: {event_desc}"
    
    return body
