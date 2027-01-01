"""Administrator page: approve staff requests and manage user access."""

import streamlit as st
from services.auth_service import (
    ADMIN,
    ALL_ROLES,
    STAFF_ROLES,
    describe_error,
    list_profiles,
    update_profile_access,
)


def _apply(admin: dict, user_id: str, message: str, **changes) -> None:
    """Save a change, then rerun so the page shows the stored result."""
    try:
        update_profile_access(admin, user_id, **changes)
    except Exception as exc:
        st.error(describe_error(exc))
        return
    st.session_state.admin_notice = message
    st.rerun()


def _render_requests(admin: dict, pending: list[dict]) -> None:
    if not pending:
        st.info("No requests are waiting for review.")
        return
    for person in pending:
        with st.container(border=True):
            info, approve, decline = st.columns([4, 1.2, 1.2], vertical_alignment="center")
            with info:
                # st.text, not markdown: names are typed by users.
                st.text(f"{person['full_name']}  ({person['email']})")
                st.caption(f"Requested: {person['requested_role']} · Joined {person['created_at'][:10]}")
            if approve.button("Approve", key=f"approve_{person['id']}", use_container_width=True):
                _apply(
                    admin, person["id"], "Request approved.",
                    role=person["requested_role"], requested_role=None,
                )
            if decline.button("Decline", key=f"decline_{person['id']}", use_container_width=True):
                _apply(admin, person["id"], "Request declined.", requested_role=None)


def _render_users(admin: dict, profiles: list[dict]) -> None:
    search_col, role_col = st.columns([2, 1])
    query = search_col.text_input("Search by name or email", key="admin_search").strip().lower()
    role_filter = role_col.selectbox("Role", ["All roles"] + ALL_ROLES, key="admin_role_filter")

    shown = [
        p for p in profiles
        if query in f"{p['full_name']} {p['email']}".lower() and role_filter in ("All roles", p["role"])
    ]
    if not shown:
        st.info("No users match this search.")
        return

    st.dataframe(
        [
            {
                "Name": p["full_name"],
                "Email": p["email"],
                "Role": p["role"],
                "Status": "Active" if p["is_active"] else "Suspended",
                "Joined": p["created_at"][:10],
            }
            for p in shown
        ],
        use_container_width=True,
        hide_index=True,
    )

    # The database also refuses changes to an admin's own row.
    editable = {p["id"]: p for p in shown if p["id"] != admin["id"]}
    if not editable:
        st.caption("You cannot change your own access.")
        return

    st.markdown("#### Change access")
    user_id = st.selectbox(
        "User",
        list(editable),
        format_func=lambda uid: f"{editable[uid]['full_name']} ({editable[uid]['email']})",
        key="admin_selected_user",
    )
    person = editable[user_id]
    # Widget keys include the user so switching users shows that user's values.
    with st.form(f"access_form_{user_id}"):
        role = st.selectbox("Role", ALL_ROLES, index=ALL_ROLES.index(person["role"]), key=f"role_{user_id}")
        active = st.checkbox("Account is active", value=person["is_active"], key=f"active_{user_id}")
        if role == ADMIN and person["role"] != ADMIN:
            st.warning("Administrators can change every other user's access.")
        saved = st.form_submit_button("Save changes", type="primary")

    if saved:
        changes = {"role": role, "is_active": active}
        if role in STAFF_ROLES:
            changes["requested_role"] = None
        _apply(admin, user_id, "Access updated.", **changes)


def render_admin_view() -> None:
    """Render the admin page. RLS enforces the same rule in the database."""
    admin = st.session_state.get("user") or {}
    if admin.get("role") != ADMIN:
        st.error("Administrator access is required.")
        return

    st.markdown("### **Administration**")
    st.caption("Review staff requests and manage who can use ExamPrep AI.")

    notice = st.session_state.pop("admin_notice", None)
    if notice:
        st.success(notice)

    try:
        profiles = list_profiles(admin)
    except Exception as exc:
        st.error(describe_error(exc))
        return

    pending = [p for p in profiles if p["requested_role"] and p["is_active"]]
    cols = st.columns(4)
    cols[0].metric("Users", len(profiles))
    cols[1].metric("Staff and admins", sum(p["role"] in STAFF_ROLES for p in profiles))
    cols[2].metric("Waiting for review", len(pending))
    cols[3].metric("Suspended", sum(not p["is_active"] for p in profiles))

    requests_tab, users_tab = st.tabs([f"Requests ({len(pending)})", "All users"])
    with requests_tab:
        _render_requests(admin, pending)
    with users_tab:
        _render_users(admin, profiles)
