# import streamlit as st
# import pandas as pd
# from io import BytesIO

# st.set_page_config(page_title="Rejected Filtering App", layout="wide")
# st.title("Rejected Filtering App")

# # ---------- helpers ----------
# CANDIDATE_REF_COLS = ["reference_no", "reference no", "reference number", "ref_no", "ref no"]
# DEFAULT_DISPLAY = ["Client_ID", "Reference_No", "Live_Order_Status_Last_Updated_Date", "Title_of_paper", "Journal_Short_Name", "Manuscript_ID"]

# def normalize_cols(df: pd.DataFrame) -> pd.DataFrame:
#     df = df.copy()
#     df.columns = [c.strip() for c in df.columns]
#     return df

# def find_ref_col(df: pd.DataFrame):
#     # find a column that looks like Reference_No
#     lc_map = {c: c.strip().lower().replace("  ", " ").replace("-", "_").replace(" ", "_") for c in df.columns}
#     inv = {v: k for k, v in lc_map.items()}
#     for cand in CANDIDATE_REF_COLS:
#         if cand in inv:
#             return inv[cand]
#     # fallback exact match
#     if "Reference_No" in df.columns:
#         return "Reference_No"
#     raise KeyError("Could not locate a 'Reference_No' column in the uploaded file.")

# def read_many(files):
#     """Read multiple uploaded Excel files into a list of dataframes (strings only)."""
#     dfs = []
#     for up in files:
#         try:
#             df = pd.read_excel(up, dtype=str)  # first sheet by default
#             dfs.append(normalize_cols(df))
#         except Exception as e:
#             st.error(f"Failed reading file '{up.name}': {e}")
#     return dfs

# def extract_reference_set(dfs):
#     """From a list of dataframes, extract all Reference_No values as a set."""
#     ref_set = set()
#     for df in dfs:
#         try:
#             ref_col = find_ref_col(df)
#             vals = df[ref_col].astype(str).str.strip()
#             ref_set.update(vals.dropna())
#         except Exception as e:
#             st.warning(f"Skipping a file without Reference_No: {e}")
#     # remove blanks
#     ref_set = {x for x in ref_set if x and x.lower() != "nan"}
#     return ref_set

# def concat_rows(dfs):
#     """Concatenate many rejected dataframes (keep all columns)."""
#     if not dfs:
#         return pd.DataFrame()
#     # align columns by union; pandas concat handles missing columns
#     out = pd.concat(dfs, ignore_index=True)
#     return normalize_cols(out)

# def filter_rejected_rows(rejected_df: pd.DataFrame, exclude_refs: set) -> pd.DataFrame:
#     # find ref col in rejected rows and filter
#     ref_col = find_ref_col(rejected_df)
#     mask = ~rejected_df[ref_col].astype(str).str.strip().isin(exclude_refs)
#     filtered = rejected_df[mask].copy()
#     # ensure canonical name
#     if ref_col != "Reference_No":
#         filtered = filtered.rename(columns={ref_col: "Reference_No"})
#     # clean Reference_No
#     filtered["Reference_No"] = filtered["Reference_No"].astype(str).str.strip()
#     return filtered

# def sort_client_then_date(df: pd.DataFrame) -> pd.DataFrame:
#     if "Client_ID" not in df.columns:
#         st.error("Column 'Client_ID' not found in rejected rows.")
#         return df

#     df = df.copy()
#     df["Client_ID"] = df["Client_ID"].astype(str).str.strip()
#     # keep only valid client ids YYYYNNN (7 digits)
#     valid = df["Client_ID"].str.fullmatch(r"\d{7}", na=False)
#     df = df[valid].copy()

#     df["Year"] = pd.to_numeric(df["Client_ID"].str.slice(0, 4), errors="coerce")
#     df["Seq"]  = pd.to_numeric(df["Client_ID"].str.slice(4), errors="coerce")

#     # parse date robustly
#     date_col = "Live_Order_Status_Last_Updated_Date"
#     if date_col in df.columns:
#         s = df[date_col].astype(str).str.strip()
#         d1 = pd.to_datetime(s, errors="coerce", dayfirst=True)
#         # try alternate parsing for the ones that failed
#         need = d1.isna()
#         if need.any():
#             d2 = pd.to_datetime(s[need], errors="coerce", dayfirst=False)
#             d1.loc[need] = d2
#         df["_LastUpdated"] = d1
#     else:
#         df["_LastUpdated"] = pd.NaT
#         st.warning(f"'{date_col}' column not found; date sort will be neutral.")

#     df = df.dropna(subset=["Year", "Seq"]).copy()
#     df_sorted = df.sort_values(["Year", "Seq", "_LastUpdated"], ascending=[True, True, True]).drop(columns=["Year", "Seq", "_LastUpdated"], errors="ignore")
#     return df_sorted.reset_index(drop=True)

# def download_excel(df: pd.DataFrame, filename: str, label: str):
#     buf = BytesIO()
#     with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
#         df.to_excel(writer, index=False)
#     st.download_button(label=label, data=buf.getvalue(), file_name=filename)

# # ---------- UI: two upload sections ----------
# st.subheader("File upload")
# col1, col2 = st.columns(2)

# with col1:
#     st.markdown("**Published / Submission files (multiple)**")
#     published_files = st.file_uploader("Upload Published & Submission files", type=["xlsx"], accept_multiple_files=True, key="pub_multi")
#     st.caption("Upload all files that contribute to the exclusion list (e.g., Published_Details, Submission export).")

# with col2:
#     st.markdown("**Rejected files (multiple)**")
#     rejected_files = st.file_uploader("Upload Rejected files", type=["xlsx"], accept_multiple_files=True, key="rej_multi")

# process_btn = st.button("Run pipeline")

# if process_btn:
#     if not rejected_files:
#         st.error("Please upload at least one Rejected file.")
#         st.stop()

#     # Stage 1 & 2: Published + Submission -> exclusion set
#     pub_sub_dfs = read_many(published_files) if published_files else []
#     exclude_refs = extract_reference_set(pub_sub_dfs)

#     # Stage 3: Rejected rows (concat)
#     rejected_dfs = read_many(rejected_files)
#     rejected_all = concat_rows(rejected_dfs)

#     # Stage 4: Filter rejected by exclusion set
#     filtered_rejected = filter_rejected_rows(rejected_all, exclude_refs)

#     # Stage 5 already embedded (we kept full rows for matches)
#     # Stage 6 & 7: sort by Client_ID, then date
#     final_sorted = sort_client_then_date(filtered_rejected)

#     st.success(f"Done! Rows after filtering & sorting: {len(final_sorted)}")
#     download_excel(final_sorted, "Filtered_Rejected_sorted_by_date.xlsx", "Download final Excel")

#     # ---------- Viewer with search & column picker ----------
#     st.subheader("Preview & filter")

#     # Column picker
#     # Use only columns that exist, preserving your default order
#     existing_defaults = [c for c in DEFAULT_DISPLAY if c in final_sorted.columns]
#     # Allow extra columns to be selected after the defaults
#     options = list(final_sorted.columns)
#     selected_cols = st.multiselect(
#         "Choose columns to display",
#         options=options,
#         default=existing_defaults if existing_defaults else options[:6],
#     )

#     # Search filters
#     c1, c2, c3 = st.columns([1, 1, 2])
#     with c1:
#         q_client = st.text_input("Search Client_ID (contains)", "")
#     with c2:
#         q_ref = st.text_input("Search Reference_No (contains)", "")
#     with c3:
#         st.caption("Type part of a value to filter rows. Filters are case-insensitive.")

#     view_df = final_sorted.copy()
#     if q_client:
#         view_df = view_df[view_df["Client_ID"].astype(str).str.contains(q_client, case=False, na=False)]
#     if q_ref:
#         view_df = view_df[view_df["Reference_No"].astype(str).str.contains(q_ref, case=False, na=False)]

#     # Reorder to default order first, then any other selected columns
#     if selected_cols:
#         # Preserve order user picked
#         display_df = view_df[selected_cols]
#     else:
#         display_df = view_df

#     st.dataframe(display_df, use_container_width=True)
#     st.caption(f"Showing {len(display_df)} rows. Use the search boxes to filter results.")


import streamlit as st
import pandas as pd
from io import BytesIO

st.set_page_config(page_title="Rejected Filtering App", layout="wide")
st.title("Rejected Filtering App")

# ---------- helpers ----------
CANDIDATE_REF_COLS = ["reference_no", "reference no", "reference number", "ref_no", "ref no"]
DEFAULT_DISPLAY = [
    "Client_ID",
    "Reference_No",
    "Live_Order_Status_Last_Updated_Date",
    "Title_of_paper",
    "Journal_Short_Name",
    "Manuscript_ID",
]

def normalize_cols(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip() for c in df.columns]
    return df

def find_ref_col(df: pd.DataFrame):
    # find a column that looks like Reference_No
    lc_map = {c: c.strip().lower().replace("  ", " ").replace("-", "_").replace(" ", "_") for c in df.columns}
    inv = {v: k for k, v in lc_map.items()}
    for cand in CANDIDATE_REF_COLS:
        if cand in inv:
            return inv[cand]
    if "Reference_No" in df.columns:
        return "Reference_No"
    raise KeyError("Could not locate a 'Reference_No' column in the uploaded file.")

def read_many(files):
    """Read multiple uploaded Excel files into a list of dataframes (strings only)."""
    dfs = []
    for up in files or []:
        try:
            df = pd.read_excel(up, dtype=str)  # first sheet by default
            dfs.append(normalize_cols(df))
        except Exception as e:
            st.error(f"Failed reading file '{getattr(up, 'name', 'file')}': {e}")
    return dfs

def extract_reference_set(dfs):
    """From a list of dataframes, extract all Reference_No values as a set."""
    ref_set = set()
    for df in dfs:
        try:
            ref_col = find_ref_col(df)
            vals = df[ref_col].astype(str).str.strip()
            ref_set.update(vals.dropna())
        except Exception as e:
            st.warning(f"Skipping a file without Reference_No: {e}")
    # remove blanks
    ref_set = {x for x in ref_set if x and x.lower() != "nan"}
    return ref_set

def concat_rows(dfs):
    """Concatenate many rejected dataframes (keep all columns)."""
    if not dfs:
        return pd.DataFrame()
    out = pd.concat(dfs, ignore_index=True)
    return normalize_cols(out)

# def filter_rejected_rows(rejected_df: pd.DataFrame, exclude_refs: set) -> pd.DataFrame:
#     # find ref col in rejected rows and filter
#     ref_col = find_ref_col(rejected_df)
#     mask = ~rejected_df[ref_col].astype(str).str.strip().isin(exclude_refs)
#     filtered = rejected_df[mask].copy()
#     # ensure canonical name
#     if ref_col != "Reference_No":
#         filtered = filtered.rename(columns={ref_col: "Reference_No"})
#     filtered["Reference_No"] = filtered["Reference_No"].astype(str).str.strip()
#     return filtered

def filter_rejected_rows(rejected_df: pd.DataFrame, exclude_refs: set) -> pd.DataFrame:
    """
    - Remove rows where Reference_No is blank/NaN/'nan' (as string).
    - Make Reference_No unique (no repeats).
    - Still exclude anything present in exclude_refs.
    - Preserve all other columns/behaviour.
    """
    ref_col = find_ref_col(rejected_df)

    # Normalize reference values for checks
    ref_series = rejected_df[ref_col].astype(str).str.strip()

    # 1) Drop invalid reference ids: empty, 'nan' (string), or actual NaN if any slipped through
    valid_mask = (ref_series != "") & (ref_series.str.lower() != "nan")
    # (If the column somehow contained real NaNs despite dtype=str)
    valid_mask &= ~rejected_df[ref_col].isna()

    # 2) Exclude references present in published/submission sets
    keep_mask = valid_mask & ~ref_series.isin(exclude_refs)

    filtered = rejected_df.loc[keep_mask].copy()

    # Ensure canonical name
    if ref_col != "Reference_No":
        filtered = filtered.rename(columns={ref_col: "Reference_No"})

    # Final clean & dedupe by Reference_No
    filtered["Reference_No"] = filtered["Reference_No"].astype(str).str.strip()
    filtered = filtered.drop_duplicates(subset=["Reference_No"], keep="first")

    return filtered


def sort_client_then_date(df: pd.DataFrame) -> pd.DataFrame:
    if "Client_ID" not in df.columns:
        st.error("Column 'Client_ID' not found in rejected rows.")
        return df

    df = df.copy()
    df["Client_ID"] = df["Client_ID"].astype(str).str.strip()

    # keep only valid client ids YYYYNNN (7 digits)
    valid = df["Client_ID"].str.fullmatch(r"\d{7}", na=False)
    df = df[valid].copy()

    df["Year"] = pd.to_numeric(df["Client_ID"].str.slice(0, 4), errors="coerce")
    df["Seq"]  = pd.to_numeric(df["Client_ID"].str.slice(4), errors="coerce")

    # parse date robustly
    date_col = "Live_Order_Status_Last_Updated_Date"
    if date_col in df.columns:
        s = df[date_col].astype(str).str.strip()
        d1 = pd.to_datetime(s, errors="coerce", dayfirst=True)
        need = d1.isna()
        if need.any():
            d2 = pd.to_datetime(s[need], errors="coerce", dayfirst=False)
            d1.loc[need] = d2
        df["_LastUpdated"] = d1
    else:
        df["_LastUpdated"] = pd.NaT
        st.warning(f"'{date_col}' column not found; date sort will be neutral.")

    df = df.dropna(subset=["Year", "Seq"]).copy()
    df_sorted = (
        df.sort_values(["Year", "Seq", "_LastUpdated"], ascending=[True, True, True])
          .drop(columns=["Year", "Seq", "_LastUpdated"], errors="ignore")
          .reset_index(drop=True)
    )
    return df_sorted

def download_excel(df: pd.DataFrame, filename: str, label: str):
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
        df.to_excel(writer, index=False)
    st.download_button(label=label, data=buf.getvalue(), file_name=filename)

# ---------- state so preview doesn't disappear ----------
if "final_sorted" not in st.session_state:
    st.session_state.final_sorted = None

# ---------- UI: two upload sections ----------
st.subheader("File upload")
col1, col2 = st.columns(2)

with col1:
    st.markdown("**Published / Submission files (multiple)**")
    published_files = st.file_uploader(
        "Upload Published & Submission files",
        type=["xlsx"],
        accept_multiple_files=True,
        key="pub_multi"
    )
    st.caption("Upload all files used for exclusion (e.g., Published_Details, Submission export).")

with col2:
    st.markdown("**Rejected files (multiple)**")
    rejected_files = st.file_uploader(
        "Upload Rejected files",
        type=["xlsx"],
        accept_multiple_files=True,
        key="rej_multi"
    )

c_run, c_clear = st.columns([1,1])
with c_run:
    process_btn = st.button("Run pipeline")
with c_clear:
    clear_btn = st.button("Clear results")

if clear_btn:
    st.session_state.final_sorted = None
    st.success("Cleared previous results.")

if process_btn:
    if not rejected_files:
        st.error("Please upload at least one Rejected file.")
        st.stop()

    # Stage 1 & 2: Published + Submission -> exclusion set
    pub_sub_dfs = read_many(published_files) if published_files else []
    exclude_refs = extract_reference_set(pub_sub_dfs)

    # Stage 3: Rejected rows (concat)  — keep ALL rows (no dedupe)
    rejected_dfs = read_many(rejected_files)
    rejected_all = concat_rows(rejected_dfs)

    # Stage 4: Filter rejected by exclusion set
    filtered_rejected = filter_rejected_rows(rejected_all, exclude_refs)

    # Stage 5: full rows already preserved
    # Stage 6 & 7: sort by Client_ID, then by date
    final_sorted = sort_client_then_date(filtered_rejected)

    # persist so UI doesn't vanish on rerun (e.g., pressing Enter in search)
    st.session_state.final_sorted = final_sorted

    st.success(f"Done! Rows after filtering & sorting: {len(final_sorted)}")
    download_excel(final_sorted, "Filtered_Rejected_sorted_by_date.xlsx", "Download final Excel")

# ---------- Viewer with search & column picker ----------
if st.session_state.final_sorted is not None:
    final_sorted = st.session_state.final_sorted

    st.subheader("Preview & filter")

    # Column picker (keep default order if present)
    existing_defaults = [c for c in DEFAULT_DISPLAY if c in final_sorted.columns]
    options = list(final_sorted.columns)
    selected_cols = st.multiselect(
        "Choose columns to display",
        options=options,
        default=existing_defaults if existing_defaults else options[:6],
        key="col_picker"
    )

    # Search filters
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        q_client = st.text_input("Search Client_ID (contains)", "", key="client_search")
    with c2:
        q_ref = st.text_input("Search Reference_No (contains)", "", key="ref_search")
    with c3:
        st.caption("Type to filter. The table won’t disappear now 🙂")

    view_df = final_sorted.copy()
    if q_client:
        view_df = view_df[view_df["Client_ID"].astype(str).str.contains(q_client, case=False, na=False)]
    if q_ref:
        view_df = view_df[view_df["Reference_No"].astype(str).str.contains(q_ref, case=False, na=False)]

    display_df = view_df[selected_cols] if selected_cols else view_df
    st.dataframe(display_df, use_container_width=True)
    st.caption(f"Showing {len(display_df)} rows.")
else:
    st.info("Upload files and click **Run pipeline** to see the preview.")
