// Bundled with recap.js by prepare.py. No URLs, HTML or free text are accepted.
const { createHash } = require("node:crypto");
const { S3Client, GetObjectCommand } = require("@aws-sdk/client-s3");
const {
  DynamoDBClient,
  GetItemCommand,
  PutItemCommand,
  ConditionalCheckFailedException,
} = require("@aws-sdk/client-dynamodb");
const bucket = new S3Client({});
const db = new DynamoDBClient({});
const table = process.env.TABLE;
const reply = (statusCode, body) => ({
  statusCode,
  body,
  headers: {
    "content-type": "text/plain; charset=utf-8",
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
  },
});
const codeKey = (code) => ({ id: { S: code } });
const readKey = async (code) => {
  const got = await db.send(
    new GetItemCommand({
      TableName: table,
      Key: codeKey(code),
      ConsistentRead: true,
    }),
  );
  return got.Item?.code?.S;
};
async function shorten(event) {
  if (event.headers?.origin !== "https://" + process.env.SITE)
    return reply(403, "Use the yearbook viewer");
  if (!event.body || event.body.length > 1700)
    return reply(400, "Invalid recap");
  const code = event.isBase64Encoded
    ? Buffer.from(event.body, "base64").toString("utf8")
    : event.body;
  try {
    unpackRecap(code);
  } catch {
    return reply(400, "Invalid recap");
  }
  const id =
    "S" + createHash("sha256").update(code).digest("base64url").slice(0, 12);
  try {
    await db.send(
      new PutItemCommand({
        TableName: table,
        Item: { ...codeKey(id), code: { S: code } },
        ConditionExpression: "attribute_not_exists(id)",
      }),
    );
  } catch (error) {
    if (!(error instanceof ConditionalCheckFailedException)) throw error;
    if ((await readKey(id)) !== code)
      return reply(409, "Please use the full link");
  }
  return reply(200, id);
}
exports.handler = async (event) => {
  try {
    const method = event.requestContext.http.method;
    const path = event.rawPath;
    if (path === "/api/links" && method === "POST") return await shorten(event);
    if (!["GET", "HEAD"].includes(method))
      return reply(405, "Unsupported method");
    const alias = /^\/S[0-9A-Za-z_-]{12}$/.test(path);
    if (!alias && !["/index.html", "/shared.html"].includes(path))
      return reply(404, "Page not found");
    const code = alias ? await readKey(path.slice(1)) : null;
    if (alias && !code)
      return reply(
        404,
        "Unknown yearbook. Check the link or visit https://yearbook.hammantlabs.com/",
      );
    const file = await bucket.send(
      new GetObjectCommand({
        Bucket: process.env.BUCKET,
        Key: alias ? "site/shared.html" : "site" + path,
      }),
    );
    let body = await file.Body.transformToString();
    if (code) {
      const d = unpackRecap(code);
      const title =
        (d.demo ? "Demo · " : "") +
        d.year +
        " in agents · " +
        d.sessions.toLocaleString("en-US") +
        " sessions";
      body = body
        .replace(
          'id="featured">null<',
          'id="featured">' + JSON.stringify(code) + "<",
        )
        .replaceAll("Agent Yearbook · My year in AI development", title);
    }
    return {
      statusCode: 200,
      headers: {
        "content-type": "text/html; charset=utf-8",
        "cache-control":
          "public, max-age=60, s-maxage=86400, stale-if-error=604800",
        "referrer-policy": "no-referrer",
        "x-content-type-options": "nosniff",
        "x-frame-options": "DENY",
        "permissions-policy": "camera=(), microphone=(), geolocation=()",
        "x-robots-tag": path === "/index.html" ? "index,follow" : "noindex",
      },
      body,
    };
  } catch {
    return reply(503, "Try again in a moment.");
  }
};
