import fs from "node:fs/promises";
import path from "node:path";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { getOpenApiConfig } from "./openapi-helpers.mjs";

const execFileAsync = promisify(execFile);

export async function exportBackendOpenApiDocument() {
  const config = getOpenApiConfig();

  if (isRemoteSource(config.schemaUrl)) {
    return {
      skipped: true,
      outputPath: config.schemaUrl,
    };
  }

  const backendDir = path.resolve(process.cwd(), "../backend");
  const outputPath = path.resolve(process.cwd(), config.schemaCacheFile);
  const command = [
    "run",
    "python",
    "-c",
    [
      "from forvix.main import app",
      "import json",
      "print(json.dumps(app.openapi(), ensure_ascii=False))",
    ].join("; "),
  ];

  const { stdout } = await execFileAsync("uv", command, {
    cwd: backendDir,
    maxBuffer: 1024 * 1024 * 8,
  });

  const document = JSON.parse(stdout);
  await fs.mkdir(path.dirname(outputPath), { recursive: true });
  await fs.writeFile(outputPath, JSON.stringify(document, null, 2), "utf8");

  return {
    skipped: false,
    outputPath,
  };
}

function isRemoteSource(source) {
  return source.startsWith("http://") || source.startsWith("https://");
}

if (import.meta.url === `file://${process.argv[1]}`) {
  try {
    const result = await exportBackendOpenApiDocument();
    if (result.skipped) {
      console.log(`Skipping backend export. Using remote schema source: ${result.outputPath}`);
    } else {
      console.log(`Exported backend OpenAPI schema to ${result.outputPath}`);
    }
  } catch (error) {
    console.error(error instanceof Error ? error.message : error);
    process.exitCode = 1;
  }
}
