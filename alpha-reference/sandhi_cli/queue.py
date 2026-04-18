"""
Sandhi Message Queue Operations
Handles CRUD and workflow logic for the message queue system.
"""

import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Optional, Any
from .db import get_db

def create_message(
    client_id: int,
    subject: str,
    body: str,
    template_id: str,
    scheduled_for: Optional[str] = None,
    timezone: Optional[str] = None,
    priority: int = 10,
    user_id: Optional[str] = None,
    planet: Optional[str] = None,
    operator: Optional[str] = None,
    target_type: Optional[str] = None,
    target_value: Optional[str] = None,
    house_offset: Optional[int] = None,
    t_offset_value: Optional[int] = None,
    t_offset_unit: Optional[str] = None,
    event_date: Optional[str] = None,
    metadata: Optional[Dict] = None,
) -> int:
    """
    Create a new message in the queue.
    Returns the ID of the created message.
    """
    conn = get_db()
    try:
        c = conn.cursor()
        now = datetime.now().isoformat()
        jhora_timestamp = now  # Store when message was queued
        
        meta_json = json.dumps(metadata) if metadata else None
        
        c.execute("""
            INSERT INTO message_queue (
                client_id, user_id, subject, body, template_id,
                scheduled_for, timezone, priority,
                planet, operator, target_type, target_value, house_offset,
                t_offset_value, t_offset_unit, event_date,
                metadata, jhora_timestamp,
                status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            client_id, user_id, subject, body, template_id,
            scheduled_for, timezone, priority,
            planet, operator, target_type, target_value, house_offset,
            t_offset_value, t_offset_unit, event_date,
            meta_json, jhora_timestamp,
            'queued', now, now
        ))
        
        message_id = c.lastrowid
        conn.commit()
        return message_id
    finally:
        conn.close()


def get_message(message_id: int) -> Optional[Dict]:
    """
    Fetch a single message by ID with all details.
    """
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("""
            SELECT 
                id, client_id, user_id, status, priority,
                scheduled_for, timezone,
                planet, operator, target_type, target_value, house_offset,
                t_offset_value, t_offset_unit, event_date,
                subject, body, template_id,
                metadata, jhora_timestamp,
                created_at, updated_at, sent_at
            FROM message_queue
            WHERE id = ?
        """, (message_id,))
        
        row = c.fetchone()
        if not row:
            return None
        
        cols = [d[0] for d in c.description]
        message = dict(zip(cols, row))
        
        # Parse JSON fields
        if message.get('metadata'):
            try:
                message['metadata'] = json.loads(message['metadata'])
            except:
                message['metadata'] = {}
        
        return message
    finally:
        conn.close()


def list_messages(
    client_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 10,
    offset: int = 0
) -> List[Dict]:
    """
    List messages with optional filtering.
    Returns paginated results ordered by priority, scheduled_for, created_at.
    """
    conn = get_db()
    try:
        c = conn.cursor()
        
        query = "SELECT * FROM message_queue WHERE 1=1"
        params = []
        
        if client_id is not None:
            query += " AND client_id = ?"
            params.append(client_id)
        
        if status is not None:
            query += " AND status = ?"
            params.append(status)
        
        query += " ORDER BY priority ASC, scheduled_for ASC, created_at ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        c.execute(query, params)
        rows = c.fetchall()
        
        cols = [d[0] for d in c.description]
        messages = []
        for row in rows:
            msg = dict(zip(cols, row))
            if msg.get('metadata'):
                try:
                    msg['metadata'] = json.loads(msg['metadata'])
                except:
                    msg['metadata'] = {}
            messages.append(msg)
        
        return messages
    finally:
        conn.close()


def update_message_status(message_id: int, status: str, sent_at: Optional[str] = None) -> bool:
    """
    Update message status (e.g., queued → reserved → sent).
    Optionally set sent_at timestamp.
    """
    conn = get_db()
    try:
        c = conn.cursor()
        now = datetime.now().isoformat()
        
        if status == 'sent' and sent_at is None:
            sent_at = now
        
        c.execute("""
            UPDATE message_queue
            SET status = ?, updated_at = ?, sent_at = ?
            WHERE id = ?
        """, (status, now, sent_at, message_id))
        
        conn.commit()
        return c.rowcount > 0
    finally:
        conn.close()


def reserve_next_batch(batch_size: int = 10) -> List[Dict]:
    """
    Atomically reserve the next batch of queued messages for sending.
    Returns messages with status changed to 'reserved'.
    
    Ordering: priority ASC (high priority first), scheduled_for ASC, created_at ASC
    
    Important: This transaction locks and updates rows to prevent race conditions
    between concurrent daemon processes.
    """
    conn = get_db()
    try:
        c = conn.cursor()
        now = datetime.now().isoformat()
        
        # Step 1: Select candidate IDs (ordered by priority + scheduled time)
        c.execute("""
            SELECT id FROM message_queue
            WHERE status = 'queued'
            ORDER BY priority ASC, scheduled_for ASC, created_at ASC
            LIMIT ?
        """, (batch_size,))
        
        candidate_ids = [row[0] for row in c.fetchall()]
        
        if not candidate_ids:
            return []
        
        # Step 2: Mark selected as reserved (atomic update)
        placeholders = ','.join('?' * len(candidate_ids))
        c.execute(f"""
            UPDATE message_queue
            SET status = 'reserved', updated_at = ?
            WHERE id IN ({placeholders})
        """, [now] + candidate_ids)
        
        # Step 3: Fetch the reserved messages with full details
        c.execute(f"""
            SELECT 
                id, client_id, user_id, status, priority,
                scheduled_for, timezone,
                planet, operator, target_type, target_value, house_offset,
                t_offset_value, t_offset_unit, event_date,
                subject, body, template_id,
                metadata, jhora_timestamp,
                created_at, updated_at, sent_at
            FROM message_queue
            WHERE id IN ({placeholders})
            ORDER BY priority ASC, scheduled_for ASC, created_at ASC
        """, candidate_ids)
        
        rows = c.fetchall()
        cols = [d[0] for d in c.description]
        messages = []
        for row in rows:
            msg = dict(zip(cols, row))
            if msg.get('metadata'):
                try:
                    msg['metadata'] = json.loads(msg['metadata'])
                except:
                    msg['metadata'] = {}
            messages.append(msg)
        
        conn.commit()
        return messages
    finally:
        conn.close()


def cancel_message(message_id: int) -> bool:
    """
    Cancel a queued message (change status to 'cancelled').
    """
    conn = get_db()
    try:
        c = conn.cursor()
        now = datetime.now().isoformat()
        
        c.execute("""
            UPDATE message_queue
            SET status = 'cancelled', updated_at = ?
            WHERE id = ?
        """, (now, message_id))
        
        conn.commit()
        return c.rowcount > 0
    finally:
        conn.close()


def get_template(template_id: str) -> Optional[Dict]:
    """
    Fetch an email template by ID.
    """
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("""
            SELECT id, template_id, name, subject, body, created_at
            FROM email_templates
            WHERE template_id = ?
        """, (template_id,))
        
        row = c.fetchone()
        if not row:
            return None
        
        cols = [d[0] for d in c.description]
        return dict(zip(cols, row))
    finally:
        conn.close()


def list_templates() -> List[Dict]:
    """
    Fetch all available email templates.
    """
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("""
            SELECT id, template_id, name, subject, body, created_at
            FROM email_templates
            ORDER BY created_at ASC
        """)
        
        rows = c.fetchall()
        cols = [d[0] for d in c.description]
        return [dict(zip(cols, row)) for row in rows]
    finally:
        conn.close()


def save_routine(routine_id: str, name: str, events: List[Dict], description: str = "") -> int:
    """
    Save a reusable event configuration routine.
    """
    conn = get_db()
    try:
        c = conn.cursor()
        now = datetime.now().isoformat()
        
        events_json = json.dumps(events)
        c.execute("""
            INSERT OR REPLACE INTO comms_routines
            (routine_id, name, description, events, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (routine_id, name, description, events_json, now, now))
        
        conn.commit()
        return c.lastrowid
    finally:
        conn.close()


def get_routine(routine_id: str) -> Optional[Dict]:
    """
    Fetch a saved routine by ID.
    """
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("""
            SELECT id, routine_id, name, description, events, created_at, updated_at
            FROM comms_routines
            WHERE routine_id = ?
        """, (routine_id,))
        
        row = c.fetchone()
        if not row:
            return None
        
        cols = [d[0] for d in c.description]
        routine = dict(zip(cols, row))
        
        # Parse events JSON
        if routine.get('events'):
            try:
                routine['events'] = json.loads(routine['events'])
            except:
                routine['events'] = []
        
        return routine
    finally:
        conn.close()


def list_routines() -> List[Dict]:
    """
    Fetch all saved routines.
    """
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("""
            SELECT id, routine_id, name, description, events, created_at, updated_at
            FROM comms_routines
            ORDER BY created_at DESC
        """)
        
        rows = c.fetchall()
        cols = [d[0] for d in c.description]
        routines = []
        for row in rows:
            routine = dict(zip(cols, row))
            if routine.get('events'):
                try:
                    routine['events'] = json.loads(routine['events'])
                except:
                    routine['events'] = []
            routines.append(routine)
        
        return routines
    finally:
        conn.close()


def clear_queue() -> int:
    """
    Delete all messages from queue (dangerous; for testing only).
    Returns count of deleted rows.
    """
    conn = get_db()
    try:
        c = conn.cursor()
        c.execute("DELETE FROM message_queue")
        conn.commit()
        return c.rowcount
    finally:
        conn.close()
