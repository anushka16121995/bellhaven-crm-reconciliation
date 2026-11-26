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

    for proposal in proposals:
        location = get_location(proposal)
        account = get_account(proposal)

        decision = proposal.get(
            "decision",
            "pending",
        )

        key = html.escape(
            str(proposal_key(proposal))
        )

        action = html.escape(
            proposal.get("action", "")
        )

        website_name = html.escape(
            location.get("name", "CRM-only account")
        )

        if location:
            website_address_value = (
                f"{location.get('address', '')}, "
                f"{location.get('city', '')}, "
                f"{location.get('state', '')} "
                f"{location.get('zip', '')}"
            )
        else:
            website_address_value = (
                "Not listed on current website"
            )

        website_address = html.escape(
            website_address_value
        )

        crm_name = html.escape(
            account.get("name", "New CRM account")
        )

        crm_parent = html.escape(
            account.get(
                "parent_name",
                "No parent information",
            )
        )

        evidence = proposal.get(
            "evidence",
            {},
        )

        evidence_text = html.escape(
            json.dumps(evidence)
        )

        target_text = html.escape(
            json.dumps(
                proposal.get("target", {}),
                indent=2,
            )
        )

        billing_text = (
            f"Revenue: ${account.get('lifetime_revenue', 0):,.0f}"
            f"<br>"
            f"Outstanding AR: "
            f"${account.get('outstanding_ar', 0):,.0f}"
        )

        if decision == "pending":
            decision_html = f"""
                <form method="post"
                      action="/decision">
                    <input type="hidden"
                           name="proposal_key"
                           value="{key}">

                    <button name="decision"
                            value="approved"
                            class="approve">
                        Approve
                    </button>

                    <button name="decision"
                            value="rejected"
                            class="reject">
                        Reject
                    </button>
                </form>
            """
        else:
            decision_html = (
                f"<strong>{html.escape(decision)}</strong>"
            )

        rows.append(
            f"""
            <tr>
                <td><strong>{action}</strong></td>

                <td>
                    <strong>{website_name}</strong>
                    <br>
                    {website_address}
                </td>

                <td>
                    <strong>{crm_name}</strong>
                    <br>
                    Parent: {crm_parent}
                </td>

                <td>{evidence_text}</td>

                <td>{billing_text}</td>

                <td>
                    <pre>{target_text}</pre>
                </td>

                <td>{decision_html}</td>
            </tr>
            """
        )

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Bellhaven Proposal Review</title>

        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 25px;
                background: #f4f6f8;
                color: #222;
            }}

            h1 {{
                color: #24594c;
            }}

            table {{
                width: 100%;
                border-collapse: collapse;
                background: white;
                font-size: 13px;
            }}

            th {{
                background: #24594c;
                color: white;
                padding: 10px;
                text-align: left;
            }}

            td {{
                border: 1px solid #d5dadd;
                padding: 10px;
                vertical-align: top;
            }}

            tr:nth-child(even) {{
                background: #f8fafb;
            }}

            pre {{
                white-space: pre-wrap;
                max-width: 240px;
                margin: 0;
            }}

            button {{
                border: none;
                color: white;
                padding: 8px 12px;
                margin: 3px;
                cursor: pointer;
                border-radius: 4px;
            }}

            .approve {{
                background: #18864b;
            }}

            .reject {{
                background: #c0392b;
            }}

            .summary {{
                background: white;
                padding: 15px;
                margin-bottom: 15px;
                border-left: 5px solid #c9a227;
            }}
        </style>
    </head>

    <body>
        <h1>Bellhaven CRM Proposal Review</h1>

        <div class="summary">
            Review the evidence before approving a proposal.
            Approval writes to the CRM. Rejection leaves the
            CRM unchanged.
        </div>

        <table>
            <thead>
                <tr>
                    <th>Action</th>
                    <th>Website Evidence</th>
                    <th>CRM Evidence</th>
                    <th>Match Evidence</th>
                    <th>Billing Evidence</th>
                    <th>Proposed Change</th>
                    <th>Decision</th>
                </tr>
            </thead>

            <tbody>
                {"".join(rows)}
            </tbody>
        </table>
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