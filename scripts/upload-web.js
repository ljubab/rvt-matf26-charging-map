// salje sve fajlove iz web/ u S3 bucket, svaki sa ispravnim ContentType
// pokretanje: bin\npm run upload

import { readdir, readFile } from "node:fs/promises";
import path from "node:path";
import { S3Client, PutObjectCommand } from "@aws-sdk/client-s3";

// konstante
const BUCKET = "chargers-web-local";
const WEB_DIR = "web";

// tipovi fajlova
const CONTENT_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".ico": "image/x-icon",
};

// klijent
const s3 = new S3Client({ forcePathStyle: true });

// spisak fajlova, i petlja koja ih salje
const files = (await readdir(WEB_DIR, { withFileTypes: true})).filter((entry) => entry.isFile());

for (const file of files) {
  const extension = path.extname(file.name).toLowerCase();
  const contentType = CONTENT_TYPES[extension] ?? "application/octet-stream";

  await s3.send(
    new PutObjectCommand({
      Bucket: BUCKET,
      Key: file.name,
      Body: await readFile(path.join(WEB_DIR, file.name)),
      ContentType: contentType,
    })
  );

  console.log(`${file.name}  ->  s3://${BUCKET}/${file.name}  (${contentType})`);
}

// adresa stranice
const apiUrl = process.argv[2];
const pageUrl = `http://${BUCKET}.s3-website.localhost:4566/index.html`;

console.log(`\nPostavljeno fajlova: ${files.length}`);
console.log(apiUrl ? `Stranica: ${pageUrl}?api=${apiUrl}` : `Stranica: ${pageUrl}?api=<adresa iz npm run url>`);