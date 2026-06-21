# Role hierarchy visualization using Graphviz tree diagram
import streamlit as st
from queries import get_role_hierarchy

st.title(":deciduous_tree: Role Hierarchy")
st.caption("Visual tree of role grants — includes account roles, database roles, and instance roles.")

try:
    df = get_role_hierarchy()
except Exception as e:
    st.error(f"Error querying role hierarchy: {e}")
    st.stop()

if df.empty:
    st.info("No role hierarchy data found.")
    st.stop()

# Filters
col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    all_roles = sorted(set(df["CHILD_ROLE"].dropna().tolist() + df["PARENT_ROLE"].dropna().tolist()))
    focus_role = st.selectbox("Focus on Role", ["All"] + all_roles, key="hier_role")
with col_f2:
    role_type_options = sorted(df["ROLE_TYPE"].dropna().unique().tolist())
    role_type_filter = st.multiselect("Role Type", role_type_options, default=role_type_options, key="hier_type")
with col_f3:
    direction = st.radio("Direction", ["Top-Down", "Left-Right"], horizontal=True, key="hier_dir")

# Apply role type filter
df_filtered = df[df["ROLE_TYPE"].isin(role_type_filter)]

# Filter to relevant edges if a role is selected
if focus_role != "All":
    ancestors = set()
    descendants = set()

    def find_ancestors(role, edges_df, visited):
        parents = edges_df[edges_df["CHILD_ROLE"] == role]["PARENT_ROLE"].tolist()
        for p in parents:
            if p not in visited:
                visited.add(p)
                find_ancestors(p, edges_df, visited)

    def find_descendants(role, edges_df, visited):
        children = edges_df[edges_df["PARENT_ROLE"] == role]["CHILD_ROLE"].tolist()
        for c in children:
            if c not in visited:
                visited.add(c)
                find_descendants(c, edges_df, visited)

    find_ancestors(focus_role, df_filtered, ancestors)
    find_descendants(focus_role, df_filtered, descendants)

    relevant_roles = ancestors | descendants | {focus_role}
    filtered = df_filtered[df_filtered["CHILD_ROLE"].isin(relevant_roles) | df_filtered["PARENT_ROLE"].isin(relevant_roles)]
else:
    filtered = df_filtered.drop_duplicates(subset=["CHILD_ROLE", "PARENT_ROLE"])

# Build sets of role types for node styling
db_roles = set()
instance_roles = set()
for _, row in filtered.iterrows():
    if row["ROLE_TYPE"] == "DATABASE_ROLE":
        db_context = str(row["DATABASE_CONTEXT"]) if row["DATABASE_CONTEXT"] else ""
        label = f"{row['PARENT_ROLE']}"
        if db_context:
            label = f"{db_context}.{row['PARENT_ROLE']}"
        db_roles.add(str(row["PARENT_ROLE"]))
    elif row["ROLE_TYPE"] == "INSTANCE_ROLE":
        instance_roles.add(str(row["PARENT_ROLE"]))

# Build Graphviz DOT
rankdir = "TB" if direction == "Top-Down" else "LR"
dot_lines = [
    f"digraph role_hierarchy {{",
    f"  rankdir={rankdir};",
    f'  bgcolor="#0E1117";',
    f'  node [shape=box, style="filled,rounded", fillcolor="#1A1F2B", fontcolor="#E8ECF0", color="#00833E", fontname="Helvetica", fontsize=10];',
    f'  edge [color="#4A5568", arrowsize=0.7];',
    f"",
    f"  // Legend",
    f'  subgraph cluster_legend {{',
    f'    label="Legend"; fontcolor="#8B9DAF"; fontsize=9; style=dashed; color="#2D3748";',
    f'    "Account Role" [fillcolor="#1A1F2B", color="#00833E"];',
    f'    "Database Role" [fillcolor="#1B3A4B", color="#3B82F6"];',
    f'    "Instance Role" [fillcolor="#2D1B4E", color="#A855F7"];',
    f"  }}",
]

# Style database roles (blue)
for r in db_roles:
    dot_lines.append(f'  "{r}" [fillcolor="#1B3A4B", color="#3B82F6", fontcolor="#93C5FD"];')

# Style instance roles (purple)
for r in instance_roles:
    dot_lines.append(f'  "{r}" [fillcolor="#2D1B4E", color="#A855F7", fontcolor="#D8B4FE"];')

# Highlight focus role
if focus_role != "All":
    dot_lines.append(f'  "{focus_role}" [fillcolor="#00833E", fontcolor="white", penwidth=2];')

# Edges
for _, row in filtered.iterrows():
    parent = str(row["PARENT_ROLE"])
    child = str(row["CHILD_ROLE"])
    role_type = str(row["ROLE_TYPE"])

    edge_color = "#4A5568"
    if role_type == "DATABASE_ROLE":
        edge_color = "#3B82F6"
    elif role_type == "INSTANCE_ROLE":
        edge_color = "#A855F7"

    dot_lines.append(f'  "{child}" -> "{parent}" [color="{edge_color}"];')

dot_lines.append("}")
dot_source = "\n".join(dot_lines)

# Render
st.subheader("Role Hierarchy Tree")
st.caption("Arrow: A → B means A is granted role B. Green = account roles, Blue = database roles, Purple = instance roles.")

st.graphviz_chart(dot_source, use_container_width=True)

# Stats
st.divider()
st.subheader("Hierarchy Statistics")

account_roles_count = len(df_filtered[df_filtered["ROLE_TYPE"] == "ROLE"])
db_roles_count = len(df_filtered[df_filtered["ROLE_TYPE"] == "DATABASE_ROLE"])
instance_roles_count = len(df_filtered[df_filtered["ROLE_TYPE"] == "INSTANCE_ROLE"])

with st.container(horizontal=True):
    st.metric("Total Roles", len(all_roles), border=True)
    st.metric("Account Role Grants", account_roles_count, border=True)
    st.metric("Database Role Grants", db_roles_count, border=True)
    st.metric("Instance Role Grants", instance_roles_count, border=True)

# Data table
st.divider()
st.subheader("Grant Detail")
with st.container(border=True):
    st.dataframe(filtered, hide_index=True, use_container_width=True, height=300)
