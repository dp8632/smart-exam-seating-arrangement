# seating.py
import pandas as pd
from typing import Dict, List, Tuple

def build_rooms_structure(rooms_df: pd.DataFrame):
    """
    Build per-room structures:
      rooms[room_id] = {
          'max_row': int, 'max_col': int,
          'layout': 2D list (rows x cols) initially None,
          'seat_map': {(row,col): seat_id},
          'accessible_map': {(row,col): accessible_flag}
      }
    """
    rooms: Dict[str, Dict] = {}
    for room_id, group in rooms_df.groupby('room_id', sort=True):
        max_row = int(group['row'].max())
        max_col = int(group['col'].max())
        layout = [[None for _ in range(max_col)] for _ in range(max_row)]
        seat_map = {}
        accessible_map = {}
        for _, r in group.iterrows():
            seat_map[(int(r['row']), int(r['col']))] = r['seat_id']
            accessible_map[(int(r['row']), int(r['col']))] = int(r['accessible'])
        rooms[room_id] = {
            'max_row': max_row,
            'max_col': max_col,
            'layout': layout,
            'seat_map': seat_map,
            'accessible_map': accessible_map
        }
    return rooms

def _column_major_positions(max_row: int, max_col: int) -> List[Tuple[int,int]]:
    """Return list of (row,col) positions in column-major order (col 1..max_col, row 1..max_row)."""
    positions = []
    for c in range(1, max_col+1):
        for r in range(1, max_row+1):
            positions.append((r, c))
    return positions

def assign_seating(students_df: pd.DataFrame, rooms_df: pd.DataFrame, lookahead: int = 20):
    """
    Main assignment function.
    - Pre-assigns all students with needs_access==1 into accessible seats (in column-major order across rooms).
    - Then fills remaining seats column-major per room, attempting to keep consecutive IDs vertically,
      and avoiding left-neighbor same-course adjacency by doing a small lookahead swap.
    Returns: list of assignment dicts with keys:
       student_id, course, needs_access, room_id, seat_id, row, col
    """
    # sort students by id ascending
    students_sorted = students_df.sort_values(by='id').to_dict('records')

    # build rooms structure
    rooms = build_rooms_structure(rooms_df)

    # build global accessible seats list in order: rooms sorted by room_id, then column-major within room
    accessible_seats = []
    for room_id in sorted(rooms.keys()):
        max_row = rooms[room_id]['max_row']
        max_col = rooms[room_id]['max_col']
        for (r, c) in _column_major_positions(max_row, max_col):
            if rooms[room_id]['accessible_map'].get((r, c), 0) == 1:
                accessible_seats.append((room_id, r, c, rooms[room_id]['seat_map'][(r, c)]))

    # Extract students who need access and others
    need_access_students = [s for s in students_sorted if int(s.get('needs_access', 0)) == 1]
    remaining_students = [s for s in students_sorted if int(s.get('needs_access', 0)) == 0]

    # Pre-assign accessible students to accessible seats (in order)
    if len(need_access_students) > len(accessible_seats):
        raise ValueError(f"Not enough accessible seats ({len(accessible_seats)}) for students needing access ({len(need_access_students)}).")

    assignments = {}  # (room_id, row, col) -> student_dict

    for i, stu in enumerate(need_access_students):
        room_id, r, c, seat_id = accessible_seats[i]
        rooms[room_id]['layout'][r-1][c-1] = stu.copy()
        # we may want to include seat_id later from seat_map
        assignments[(room_id, r, c)] = stu.copy()

    # Now fill remaining seats per room, column-major
    # remaining_students is ordered by id ascending
    for room_id in sorted(rooms.keys()):
        room = rooms[room_id]
        max_row = room['max_row']
        max_col = room['max_col']
        pos_list = _column_major_positions(max_row, max_col)

        for (r, c) in pos_list:
            # skip if already assigned
            if room['layout'][r-1][c-1] is not None:
                continue

            if not remaining_students:
                break  # no more students

            # determine left neighbor course if exists and already assigned (same room, col-1)
            left_course = None
            if c > 1:
                left_assigned = room['layout'][r-1][c-2]
                if left_assigned is not None:
                    left_course = left_assigned.get('course')

            # find candidate in remaining_students with constraints:
            #  - must not require accessible seat (they shouldn't because we preassigned), but allow if seat accessible
            #  - must not have same course as left neighbor (if left_course is not None)
            selected_index = None
            limit = min(lookahead, len(remaining_students))
            for idx in range(limit):
                cand = remaining_students[idx]
                cand_needs_access = int(cand.get('needs_access', 0))
                seat_accessible = int(room['accessible_map'].get((r, c), 0))
                # skip if candidate needs access but seat isn't accessible (shouldn't happen since preassigned)
                if cand_needs_access == 1 and seat_accessible == 0:
                    continue
                # avoid left-neighbor same course
                if left_course is not None and cand.get('course') == left_course:
                    continue
                # candidate ok
                selected_index = idx
                break

            if selected_index is None:
                # no candidate in lookahead satisfies constraint -> pick next student (may cause violation)
                selected_index = 0

            candidate = remaining_students.pop(selected_index)
            room['layout'][r-1][c-1] = candidate
            assignments[(room_id, r, c)] = candidate

    # After filling all rooms, if remaining_students still not empty -> not enough seats
    if remaining_students:
        raise ValueError(f"Not enough seats for all students. {len(remaining_students)} student(s) left unassigned.")

    # Build final assignment list with seat_ids and coordinates
    final_assignments = []
    for room_id in sorted(rooms.keys()):
        room = rooms[room_id]
        for r in range(1, room['max_row'] + 1):
            for c in range(1, room['max_col'] + 1):
                seat_id = room['seat_map'].get((r, c))
                occupant = room['layout'][r-1][c-1]
                if occupant is None:
                    # optionally include empty seats
                    final_assignments.append({
                        'student_id': None,
                        'course': None,
                        'needs_access': None,
                        'room_id': room_id,
                        'seat_id': seat_id,
                        'row': r,
                        'col': c
                    })
                else:
                    final_assignments.append({
                        'student_id': int(occupant['id']),
                        'course': occupant['course'],
                        'needs_access': int(occupant.get('needs_access', 0)),
                        'room_id': room_id,
                        'seat_id': seat_id,
                        'row': r,
                        'col': c
                    })

    return final_assignments


