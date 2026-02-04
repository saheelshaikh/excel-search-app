from flask import Flask, render_template, request, send_file, redirect, url_for
import pandas as pd
import io

app = Flask(__name__)

df = None        # stores uploaded excel permanently
filtered_df = None

def load_excel(file):
    raw = pd.read_excel(file, header=None)

    # Find header row (row that contains "Sr")
    header_row = None
    for i in range(len(raw)):
        row_vals = raw.iloc[i].astype(str).str.lower().tolist()
        if "sr" in row_vals:
            header_row = i
            break

    if header_row is None:
        raise Exception("Header row with 'Sr' not found")

    # Set header
    df = raw.iloc[header_row+1:].copy()
    df.columns = raw.iloc[header_row]
    df.columns = df.columns.astype(str).str.strip()

    # Remove repeated header rows inside data
    df = df[df["Sr"].astype(str).str.lower() != "sr"]

    # Drop empty rows
    df = df.dropna(how="all")

    # Remove completely empty or garbage columns (like the "8" column and "nan")
    df = df.loc[:, ~df.columns.astype(str).str.lower().isin(["nan", "none"])]

    # Also drop first column if it is unnamed or empty
    first_col = str(df.columns[0]).lower()
    if first_col.startswith("unnamed") or first_col.strip() == "":
        df = df.iloc[:, 1:]

    # Drop old Sr column
    if "Sr" in df.columns:
        df = df.drop(columns=["Sr"])

    # Add clean serial number
    df.insert(0, "Sr", range(1, len(df) + 1))

    return df


@app.route("/", methods=["GET", "POST"])
def index():
    global df, filtered_df

    # FILE UPLOAD (only when file is chosen)
    if request.method == "POST" and "file" in request.files and request.files["file"].filename != "":
        file = request.files["file"]
        df = load_excel(file)
        filtered_df = None
        return redirect(url_for("index"))  # redirect to avoid reupload problem

    # SEARCH (no file required)
    if request.method == "POST" and "search_id" in request.form:
        search_id = request.form.get("search_id")

        if df is not None and search_id:
            id_col = None
            for col in df.columns:
                col_clean = str(col).lower().replace(" ", "")
                if col_clean in ["idsaned", "riderid", "courierid", "orderid"]:
                    id_col = col
                    break

            if id_col:
                df[id_col] = df[id_col].astype(str).str.strip()
                filtered_df = df[df[id_col] == search_id]

    return render_template(
        "index.html",
        tables=df.to_html(index=False) if df is not None else None,
        filtered=filtered_df.to_html(index=False) if filtered_df is not None else None
    )


@app.route("/download", methods=["POST"])
def download():
    global filtered_df

    output = io.BytesIO()
    filtered_df.to_excel(output, index=False)
    output.seek(0)

    return send_file(output, download_name="searched_result.xlsx", as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True)