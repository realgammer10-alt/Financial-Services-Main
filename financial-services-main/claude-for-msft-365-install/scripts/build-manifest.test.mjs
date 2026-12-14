import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createServer } from "node:http";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(new URL("./build-manifest.mjs", import.meta.url));

test("does not print sensitive manifest values", async (t) => {
  const template = [
    '<SourceLocation DefaultValue="https://example.test/taskpane?m=tag"/>',
    '<Url id="Taskpane.Url" DefaultValue="https://example.test/taskpane?m=tag"/>',
  ].join("");
  const server = createServer((_, response) => {
    response.writeHead(200, { "content-type": "application/xml" });
    response.end(template);
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => server.close());

  const directory = mkdtempSync(join(tmpdir(), "manifest-test-"));
  t.after(() => rmSync(directory, { recursive: true, force: true }));
  const output = join(directory, "manifest.xml");
  const secret = "not-for-logs";
  const result = spawnSync(
    process.execPath,
    [script, "office", output, `azure_api_key=${secret}`, `gateway_token=${secret}`],
    {
      encoding: "utf8",
      env: {
        ...process.env,
        MANIFEST_URL: `http://127.0.0.1:${server.address().port}/manifest.xml`,
      },
    },
  );
  const logs = result.stdout + result.stderr;

  assert.equal(result.status, 0, result.stderr);
  assert.equal(logs.includes(secret), false);
  assert.match(result.stderr, /azure_api_key=\[REDACTED\]/);
  assert.match(result.stdout, /params: azure_api_key, gateway_token/);
  assert.match(readFileSync(output, "utf8"), /azure_api_key=not-for-logs/);
});
