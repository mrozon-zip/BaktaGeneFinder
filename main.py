import streamlit as st
import pandas as pd
from io import BytesIO


REQUIRED_COLUMNS = {
    "Product": ["product", "Product"],
    "Gene": ["gene", "Gene"],
    "Locus Tag": ["locus tag", "locus_tag", "Locus Tag", "Locus_Tag"],
    "Start": ["start", "Start"],
    "Stop": ["stop", "Stop", "end", "End"],
    "Strand": ["strand", "Strand"],
}


def find_column(df: pd.DataFrame, possible_names: list[str]) -> str | None:
    normalized = {col.lower().replace("_", " ").strip(): col for col in df.columns}

    for name in possible_names:
        key = name.lower().replace("_", " ").strip()
        if key in normalized:
            return normalized[key]

    return None



def load_bakta_file(uploaded_file) -> pd.DataFrame:
    df = pd.read_csv(uploaded_file, sep="\t", skiprows=5)
    df.columns = [col.lstrip("#").strip() for col in df.columns]
    return df


def prepare_results(df: pd.DataFrame, terms: list[str]) -> pd.DataFrame:
    column_map = {}

    for output_name, possible_names in REQUIRED_COLUMNS.items():
        found = find_column(df, possible_names)
        if found:
            column_map[output_name] = found

    if "Product" not in column_map:
        st.error("Nie znaleziono kolumny `Product` w pliku.")
        st.stop()

    results = []

    for _, row in df.iterrows():
        product = str(row[column_map["Product"]])

        matched_terms = [
            term for term in terms
            if term.lower() in product.lower()
        ]

        if matched_terms:
            for term in matched_terms:
                results.append({
                    "Search Term": term,
                    "Number of Matching Terms in Product": len(matched_terms),
                    "Product": product,
                    "Gene": row[column_map["Gene"]] if "Gene" in column_map else "",
                    "Locus Tag": row[column_map["Locus Tag"]] if "Locus Tag" in column_map else "",
                    "Start": row[column_map["Start"]] if "Start" in column_map else "",
                    "Stop": row[column_map["Stop"]] if "Stop" in column_map else "",
                    "Strand": row[column_map["Strand"]] if "Strand" in column_map else "",
                })

    return pd.DataFrame(results)


def dataframe_to_excel(df: pd.DataFrame) -> bytes:
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="gene_search_results")

    return output.getvalue()


st.set_page_config(
    page_title="Bakta Gene Finder",
    layout="wide"
)

st.title("Bakta Gene Finder")
st.write(
    "Upload a Bakta annotation file and search for genes or functions "
    "by checking whether your terms are present in the `Product` column."
)

uploaded_files = st.file_uploader(
    "Upload one or more Bakta annotation files",
    type=["tabular", "tsv", "txt"],
    accept_multiple_files=True
)

terms_input = st.text_area(
    "Enter search terms separated by commas",
    placeholder="lysine, decarboxylase, bacteriocin, lysA, DnaA"
)

if uploaded_files and terms_input:
    terms = [
        term.strip()
        for term in terms_input.split(",")
        if term.strip()
    ]

    all_results = []

    for uploaded_file in uploaded_files:
        st.divider()
        st.subheader(f"Results for: {uploaded_file.name}")

        df = load_bakta_file(uploaded_file)
        results = prepare_results(df, terms)

        if results.empty:
            st.warning("No matching products found.")
            continue

        results.insert(0, "Organism/File", uploaded_file.name)

        st.write(f"Found **{len(results)} matching rows**.")
        st.dataframe(results, use_container_width=True)

        csv = results.to_csv(index=False).encode("utf-8")

        st.download_button(
            label=f"Download CSV for {uploaded_file.name}",
            data=csv,
            file_name=f"{uploaded_file.name}_gene_search_results.csv",
            mime="text/csv"
        )

        all_results.append(results)

    if all_results:
        combined = pd.concat(all_results, ignore_index=True)

        st.divider()
        st.subheader("Combined results from all files")
        st.dataframe(combined, use_container_width=True)

        combined_csv = combined.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download combined CSV",
            data=combined_csv,
            file_name="combined_bakta_gene_search_results.csv",
            mime="text/csv"
        )