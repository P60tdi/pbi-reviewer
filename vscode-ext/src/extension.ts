import * as vscode from "vscode";

type Action = {
  id: string;
  type: string;
  scope: string;
  target: string;
  params: Record<string, unknown>;
  reason: string;
  risk: string;
  confidence: number;
};

type ScanResponse = {
  session_id: string;
  project_path: string;
  findings: {
    used_measures: string[];
    used_columns: string[];
    unused_measures: string[];
    unused_columns: string[];
  };
};

const ENGINE_BASE_URL = "http://localhost:8732";

export function activate(context: vscode.ExtensionContext): void {
  const command = vscode.commands.registerCommand("pbi-reviewer.scanPbipProject", async () => {
    const picked = await vscode.window.showOpenDialog({
      canSelectMany: false,
      canSelectFolders: true,
      canSelectFiles: false,
      openLabel: "Select PBIP root folder"
    });
    if (!picked || picked.length === 0) {
      return;
    }

    const projectPath = picked[0].fsPath;
    await vscode.window.withProgress(
      {
        location: vscode.ProgressLocation.Notification,
        title: "PBI Reviewer scan",
        cancellable: false
      },
      async () => {
        const scan = await postJson<ScanResponse>("/scan", { project_path: projectPath });
        const recsResponse = await getJson<{ recommendations: Action[] }>("/recommendations");
        showResultsWebview(context, scan, recsResponse.recommendations);
      }
    );
  });

  context.subscriptions.push(command);
}

export function deactivate(): void {
  // no-op
}

function showResultsWebview(
  context: vscode.ExtensionContext,
  scan: ScanResponse,
  recommendations: Action[]
): void {
  const panel = vscode.window.createWebviewPanel(
    "pbiReviewerResults",
    "PBI Reviewer Results",
    vscode.ViewColumn.One,
    { enableScripts: true }
  );

  panel.webview.html = renderHtml(scan, recommendations);

  panel.webview.onDidReceiveMessage(
    async (message: { type: string; actionIds: string[] }) => {
      try {
        if (message.type === "export-script") {
          const params = new URLSearchParams();
          for (const id of message.actionIds) {
            params.append("action_ids", id);
          }

          await postJson("/plan", { action_ids: message.actionIds });
          const script = await getText(`/export/te2-script?${params.toString()}`);

          const doc = await vscode.workspace.openTextDocument({
            language: "csharp",
            content: script
          });
          await vscode.window.showTextDocument(doc, vscode.ViewColumn.Beside);
          return;
        }

        if (message.type === "export-bundle") {
          const params = new URLSearchParams();
          for (const id of message.actionIds) {
            params.append("action_ids", id);
          }
          const raw = await getBytes(`/export/bundle?${params.toString()}`);
          const uri = await vscode.window.showSaveDialog({
            title: "Save PBI Reviewer Bundle",
            filters: { Zip: ["zip"] },
            saveLabel: "Save bundle",
            defaultUri: vscode.Uri.file("pbi-reviewer-bundle.zip")
          });
          if (!uri) {
            return;
          }
          await vscode.workspace.fs.writeFile(uri, raw);
          vscode.window.showInformationMessage(`Saved bundle: ${uri.fsPath}`);
        }
      } catch (error) {
        const detail = error instanceof Error ? error.message : String(error);
        vscode.window.showErrorMessage(`PBI Reviewer export failed: ${detail}`);
      }
    },
    undefined,
    context.subscriptions
  );
}

function renderHtml(scan: ScanResponse, recommendations: Action[]): string {
  const actionList = recommendations
    .map((action) => {
      const confidence = Math.round(action.confidence * 100);
      return `
        <label class="action-item">
          <input type="checkbox" value="${escapeHtml(action.id)}" checked />
          <span class="type">${escapeHtml(action.type)}</span>
          <span class="target">${escapeHtml(action.target)}</span>
          <span class="meta">risk=${escapeHtml(action.risk)}, confidence=${confidence}%</span>
          <span class="reason">${escapeHtml(action.reason)}</span>
        </label>
      `;
    })
    .join("");

  return `
  <!DOCTYPE html>
  <html lang="en">
  <head>
    <meta charset="UTF-8" />
    <style>
      body { font-family: sans-serif; padding: 16px; color: var(--vscode-editor-foreground); }
      h2, h3 { margin-bottom: 8px; }
      .summary { margin-bottom: 20px; }
      .action-list { display: flex; flex-direction: column; gap: 8px; }
      .action-item { display: grid; gap: 4px; border: 1px solid var(--vscode-panel-border); padding: 10px; border-radius: 6px; }
      .type { font-weight: 700; }
      .target { font-family: Consolas, monospace; }
      .meta { opacity: 0.8; font-size: 12px; }
      .reason { font-size: 12px; }
      button { margin-top: 16px; padding: 8px 14px; }
    </style>
  </head>
  <body>
    <h2>PBI Reviewer</h2>
    <div class="summary">
      <div><b>Project:</b> ${escapeHtml(scan.project_path)}</div>
      <div><b>Unused measures:</b> ${scan.findings.unused_measures.length}</div>
      <div><b>Unused columns:</b> ${scan.findings.unused_columns.length}</div>
      <div><b>Recommendations:</b> ${recommendations.length}</div>
    </div>
    <h3>Action Checklist</h3>
    <div class="action-list">${actionList || "<em>No recommendations available.</em>"}</div>
    <button id="exportScript">Export TE2 Script Preview</button>
    <button id="exportBundle">Export Bundle ZIP</button>
    <script>
      const vscode = acquireVsCodeApi();
      const selectedActionIds = () => Array.from(document.querySelectorAll("input[type='checkbox']:checked"))
        .map((el) => el.value);

      document.getElementById("exportScript").addEventListener("click", () => {
        const actionIds = selectedActionIds();
        vscode.postMessage({ type: "export-script", actionIds });
      });

      document.getElementById("exportBundle").addEventListener("click", () => {
        const actionIds = selectedActionIds();
        vscode.postMessage({ type: "export-bundle", actionIds });
      });
    </script>
  </body>
  </html>
  `;
}

async function postJson<T = unknown>(path: string, payload: unknown): Promise<T> {
  const response = await fetch(`${ENGINE_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return (await response.json()) as T;
}

async function getJson<T = unknown>(path: string): Promise<T> {
  const response = await fetch(`${ENGINE_BASE_URL}${path}`);
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return (await response.json()) as T;
}

async function getText(path: string): Promise<string> {
  const response = await fetch(`${ENGINE_BASE_URL}${path}`);
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return await response.text();
}

async function getBytes(path: string): Promise<Uint8Array> {
  const response = await fetch(`${ENGINE_BASE_URL}${path}`);
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return new Uint8Array(await response.arrayBuffer());
}

function escapeHtml(raw: string): string {
  return raw
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}
