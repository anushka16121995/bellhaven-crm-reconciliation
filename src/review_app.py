import html
import json
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from src.crm_client import CRMClient


PROJECT_ROOT = Path(__file__).resolve().parents[1]

PROPOSALS_FILE = (
    PROJECT_ROOT / "data" / "proposals.json"
)


def load_proposals():
    if not PROPOSALS_FILE.exists():
        return []

    content = PROPOSALS_FILE.read_text(
        encoding="utf-8"
    ).strip()

    if not content:
        return []

    return json.loads(content)


def save_proposals(proposals):
    PROPOSALS_FILE.write_text(
        json.dumps(proposals, indent=2),
        encoding="utf-8",
    )


def proposal_key(proposal):
    return proposal.get(
        "proposal_key",
        proposal.get("key"),
    )


def get_location(proposal):
    return (
        proposal.get("location")
        or proposal.get("site")
        or {}
    )


def get_account(proposal):
    return proposal.get("account") or {}


def apply_proposal(proposal, crm_client):
    action = proposal["action"]
    target = proposal.get("target", {})
    account = get_account(proposal)

    if action in {
        "update",
        "reparent",
        "stale_crm",
        "duplicate",
    }:
        crm_client.update_account(
            account["account_id"],
            target,
        )

    elif action == "create":
        crm_client.create_account(target)

    elif action == "chow_new_account":
        new_account = crm_client.create_account(
            target
        )

        new_account_id = new_account.get(
            "account_id",
            new_account.get("id"),
        )

        if not new_account_id:
            raise ValueError(
                "New CRM account ID was not returned"
            )

        crm_client.update_account(
            account["account_id"],
            {
                "chow_current_account": (
                    new_account_id
                ),
                "note": (
                    "CHOW preserved the old account. "
                    f"New account: {new_account_id}"
                ),
            },
        )

    else:
        raise ValueError(
            f"Unsupported proposal action: {action}"
        )

def render_page():
    proposals = load_proposals()
    rows = []
    details = []

    for index, proposal in enumerate(proposals):
        location = get_location(proposal)
        account = get_account(proposal)

        action = proposal.get("action", "unknown")
        decision = proposal.get("decision", "pending")

        website_name = location.get(
            "name",
            "Not listed on current website",
        )

        city = location.get("city", "")

        crm_name = account.get(
            "name",
            "No CRM account",
        )

        parent_name = account.get(
            "parent_name",
            "No parent information",
        )

        search_text = (
            f"{action} {decision} "
            f"{website_name} {crm_name} "
            f"{city}"
        ).lower()

        evidence = proposal.get("evidence") or {}

        evidence_text = json.dumps(
            evidence,
            indent=2,
        )

        target_text = json.dumps(
            proposal.get("target", {}),
            indent=2,
        )

        if decision == "pending":
            decision_badge = (
                '<span class="badge pending">Pending</span>'
            )

            decision_buttons = f"""
                <form method="post"
                      action="/decision">
                    <input type="hidden"
                           name="proposal_key"
                           value="{html.escape(str(proposal_key(proposal)))}">

                    <button class="approve-button"
                            name="decision"
                            value="approved">
                        Approve
                    </button>

                    <button class="reject-button"
                            name="decision"
                            value="rejected">
                        Reject
                    </button>
                </form>
            """
        else:
            decision_badge = f"""
                <span class="badge {decision}">
                    {html.escape(decision.title())}
                </span>
            """

            decision_buttons = (
                "<p class='muted'>Decision already recorded.</p>"
            )

        rows.append(
            f"""
            <tr
                data-search="{html.escape(search_text)}"
                data-action="{html.escape(action)}"
                data-decision="{html.escape(decision)}"
                data-name="{html.escape(website_name.lower())}"
            >
                <td>
                    <span class="action-badge">
                        {html.escape(action.replace("_", " ").title())}
                    </span>
                </td>

                <td>
                    <strong>{html.escape(website_name)}</strong>
                </td>

                <td>{html.escape(city or "—")}</td>

                <td>
                    {html.escape(crm_name)}
                    <br>
                    <small>{html.escape(parent_name)}</small>
                </td>

                <td>{decision_badge}</td>

                <td>
                    <button class="details-button"
                            onclick="openDetails('details-{index}')">
                        View details
                    </button>
                </td>
            </tr>
            """
        )

        details.append(
            f"""
            <template id="details-{index}">
                <h2>{html.escape(website_name)}</h2>
                <div class="detail-grid">
                <div class="detail-section">
                    <h3>CRM Account</h3>
                    <p>
                        <strong>{html.escape(crm_name)}</strong><br>
                        Parent: {html.escape(parent_name)}<br>
                        Account ID:
                        {html.escape(account.get("account_id", "—"))}
                    </p>
                </div>

                <div class="detail-section">
                    <h3>Website Information</h3>
                    <p>
                        Address:
                        {html.escape(location.get("address", "Not available"))}<br>
                        City:
                        {html.escape(location.get("city", "Not available"))}<br>
                        State:
                        {html.escape(location.get("state", "Not available"))}<br>
                        ZIP:
                        {html.escape(location.get("zip", "Not available"))}<br>
                        Care offerings:
                        {html.escape(location.get("care_offerings", "Not available"))}
                    </p>
                </div>

                <div class="detail-section">
                    <h3>Match Evidence</h3>
                    <pre>{html.escape(evidence_text)}</pre>
                </div>

                <div class="detail-section billing">
                    <h3>Billing Safety</h3>
                    <p>
                        Lifetime revenue:
                        ${account.get("lifetime_revenue", 0):,.0f}<br>
                        Outstanding AR:
                        ${account.get("outstanding_ar", 0):,.0f}
                    </p>
                </div>
                </div>

                <div class="detail-section">
                    <h3>Proposed Change</h3>
                    <pre>{html.escape(target_text)}</pre>
                </div>

                <div class="modal-actions">
                    {decision_buttons}
                </div>
            </template>
            """
        )

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>Bellhaven CRM Review</title>

        <style>
            * {{
                box-sizing: border-box;
            }}

            body {{
                margin: 0;
                padding: 28px;
                background: #f3f6f7;
                color: #243238;
                font-family: Arial, sans-serif;
            }}

            .container {{
                max-width: 1250px;
                margin: auto;
            }}

            h1 {{
                color: #24594c;
                margin-bottom: 6px;
            }}

            .subtitle {{
                color: #64727a;
                margin-bottom: 24px;
            }}

            .toolbar {{
                display: flex;
                gap: 12px;
                flex-wrap: wrap;
                margin-bottom: 18px;
            }}

            input,
            select {{
                padding: 11px;
                border: 1px solid #ccd6da;
                border-radius: 7px;
                font-size: 14px;
            }}

            input {{
                min-width: 300px;
            }}

            table {{
                width: 100%;
                border-collapse: collapse;
                background: white;
                border-radius: 10px;
                overflow: hidden;
                box-shadow: 0 4px 16px #dce4e7;
            }}

            th {{
                padding: 14px;
                text-align: left;
                color: white;
                background: #24594c;
            }}

            td {{
                padding: 14px;
                border-bottom: 1px solid #e3e9eb;
                vertical-align: middle;
            }}

            tr:hover {{
                background: #f5faf8;
            }}

            small,
            .muted {{
                color: #738087;
            }}

            .action-badge,
            .badge {{
                display: inline-block;
                padding: 6px 10px;
                border-radius: 999px;
                font-size: 12px;
                font-weight: bold;
            }}

            .action-badge {{
                color: white;
                background: #3578a8;
            }}

            .badge.pending {{
                color: #765600;
                background: #fff0ad;
            }}

            .badge.approved {{
                color: #11643c;
                background: #ccefd9;
            }}

            .badge.rejected {{
                color: #92271d;
                background: #ffd7d2;
            }}

            button {{
                border: 0;
                border-radius: 6px;
                padding: 9px 13px;
                color: white;
                font-weight: bold;
                cursor: pointer;
            }}

            button:hover {{
                opacity: 0.84;
            }}

            .details-button {{
                color: #24594c;
                background: #dcefe8;
            }}

            .approve-button {{
                background: #18864b;
            }}

            .reject-button {{
                background: #c0392b;
            }}
            .modal {{
                display: none;
                position: fixed;
                inset: 0;
                padding: 12px;
                background: rgba(20, 35, 40, 0.65);
                overflow-y: auto;
            }}

            .modal.open {{
                display: block;
            }}

            .modal-content {{
                position: relative;
                width: min(1100px, 100%);
                max-height: calc(100vh - 24px);
                overflow-y: auto;
                margin: auto;
                padding: 18px 22px;
                background: white;
                border-radius: 14px;
            }}

            .modal-content h2 {{
                margin: 0 0 12px;
                padding-right: 90px;
                color: #263238;
                font-size: 25px;
            }}

            .close-button {{
                position: absolute;
                top: 14px;
                right: 16px;
                color: white;
                background: #64727a;
            }}

            .detail-grid {{
                display: grid;
                grid-template-columns: 1fr 1fr;
                gap: 10px;
            }}

            .detail-section {{
                width: auto;
                min-height: 0;
                margin: 0;
                padding: 11px;
                border: 1px solid #dce4e7;
                border-radius: 9px;
            }}

            .detail-section h3 {{
                margin: 0 0 7px;
                color: #24594c;
                font-size: 16px;
            }}

            .detail-section p {{
                margin: 0;
                line-height: 1.3;
            }}

            .detail-section pre {{
                max-height: 85px;
                margin: 0;
                overflow-y: auto;
                padding: 8px;
                font-size: 12px;
            }}

            .change-section {{
                width: 100%;
                margin-top: 10px;
            }}

            @media (max-width: 700px) {{
                .detail-grid {{
                    grid-template-columns: 1fr;
                }}
            }}
        </style>
    </head>

    <body>
        <div class="container">
            <h1>Bellhaven CRM Review</h1>

            <div class="subtitle">
                Search and review proposals before CRM updates are applied.
            </div>

            <div class="toolbar">
                <input
                    id="searchBox"
                    type="text"
                    placeholder="Search facility, city, or CRM account"
                    oninput="filterRows()"
                >

                <select id="actionFilter"
                        onchange="filterRows()">
                    <option value="">All actions</option>
                    <option value="update">Update</option>
                    <option value="create">Create</option>
                    <option value="reparent">Reparent</option>
                    <option value="chow_new_account">CHOW</option>
                    <option value="stale_crm">Stale CRM</option>
                    <option value="duplicate">Duplicate</option>
                </select>

                <select id="decisionFilter"
                        onchange="filterRows()">
                    <option value="">All decisions</option>
                    <option value="pending">Pending</option>
                    <option value="approved">Approved</option>
                    <option value="rejected">Rejected</option>
                </select>

                <select id="sortBy"
                        onchange="sortRows()">
                    <option value="name">Sort by facility</option>
                    <option value="action">Sort by action</option>
                    <option value="decision">Sort by decision</option>
                </select>
            </div>

            <table>
                <thead>
                    <tr>
                        <th>Action</th>
                        <th>Facility</th>
                        <th>City</th>
                        <th>CRM Account</th>
                        <th>Decision</th>
                        <th>Details</th>
                    </tr>
                </thead>

                <tbody id="proposalBody">
                    {"".join(rows)}
                </tbody>
            </table>
        </div>

        <div id="detailsModal"
             class="modal"
             onclick="closeOnBackground(event)">
            <div class="modal-content">
                <button class="close-button"
                        onclick="closeDetails()">
                    Close
                </button>

                <div id="modalContent"></div>
            </div>
        </div>

        {"".join(details)}

        <script>
            function filterRows() {{
                const search = document
                    .getElementById("searchBox")
                    .value
                    .toLowerCase();

                const action = document
                    .getElementById("actionFilter")
                    .value;

                const decision = document
                    .getElementById("decisionFilter")
                    .value;

                document
                    .querySelectorAll("#proposalBody tr")
                    .forEach(row => {{
                        const matchesSearch =
                            row.dataset.search.includes(search);

                        const matchesAction =
                            !action ||
                            row.dataset.action === action;

                        const matchesDecision =
                            !decision ||
                            row.dataset.decision === decision;

                        row.style.display =
                            matchesSearch &&
                            matchesAction &&
                            matchesDecision
                                ? ""
                                : "none";
                    }});
            }}

            function sortRows() {{
                const body =
                    document.getElementById("proposalBody");

                const rows =
                    Array.from(body.querySelectorAll("tr"));

                const sortBy =
                    document.getElementById("sortBy").value;

                rows.sort((a, b) => {{
                    return a.dataset[sortBy]
                        .localeCompare(b.dataset[sortBy]);
                }});

                rows.forEach(row => body.appendChild(row));
            }}

            function openDetails(templateId) {{
                const template =
                    document.getElementById(templateId);

                const content =
                    document.getElementById("modalContent");

                content.innerHTML = "";
                content.appendChild(
                    template.content.cloneNode(true)
                );

                document
                    .getElementById("detailsModal")
                    .classList.add("open");
            }}

            function closeDetails() {{
                document
                    .getElementById("detailsModal")
                    .classList.remove("open");
            }}

            function closeOnBackground(event) {{
                if (event.target.id === "detailsModal") {{
                    closeDetails();
                }}
            }}
        </script>
    </body>
    </html>
    """


class ReviewHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return

        page = render_page().encode("utf-8")

        self.send_response(200)
        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8",
        )
        self.send_header(
            "Content-Length",
            str(len(page)),
        )
        self.end_headers()
        self.wfile.write(page)

    def do_POST(self):
        if self.path != "/decision":
            self.send_error(404)
            return

        content_length = int(
            self.headers.get(
                "Content-Length",
                0,
            )
        )

        body = self.rfile.read(
            content_length
        ).decode("utf-8")

        form = parse_qs(body)

        selected_key = form[
            "proposal_key"
        ][0]

        decision = form[
            "decision"
        ][0]

        proposals = load_proposals()

        selected_proposal = next(
            proposal
            for proposal in proposals
            if str(proposal_key(proposal))
            == selected_key
        )

        if selected_proposal.get(
            "decision"
        ) == "pending":

            if decision == "approved":
                crm_client = CRMClient()

                apply_proposal(
                    selected_proposal,
                    crm_client,
                )

            selected_proposal[
                "decision"
            ] = decision

            selected_proposal[
                "decided_at"
            ] = datetime.now(
                timezone.utc
            ).isoformat()

            save_proposals(proposals)

        self.send_response(303)
        self.send_header(
            "Location",
            "/",
        )
        self.end_headers()

    def log_message(self, format_string, *args):
        return


if __name__ == "__main__":
    print(
        "Review app running at "
        "http://127.0.0.1:8000"
    )

    server = HTTPServer(
        ("127.0.0.1", 8000),
        ReviewHandler,
    )

    server.serve_forever()