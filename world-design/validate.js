#!/usr/bin/env node
/**
 * Validate the three example documents against their JSON Schemas.
 *
 * Usage:
 *   npm install ajv@8 --no-save
 *   node validate.js
 */
const fs = require('fs');
const path = require('path');
const Ajv = require('ajv/dist/2020');

const root = __dirname;
const ajv = new Ajv({ allErrors: true, strict: false });

const pairs = [
  ['schemas/chapter-spec.schema.json', 'examples/matrix-chapter.json'],
  ['schemas/world-spec.schema.json', 'examples/matrix-island-determinant.json'],
  ['schemas/task-graph.schema.json', 'examples/matrix-task-graph.json'],
];

let failed = false;

for (const [schemaPath, dataPath] of pairs) {
  const schema = JSON.parse(fs.readFileSync(path.join(root, schemaPath), 'utf8'));
  const data = JSON.parse(fs.readFileSync(path.join(root, dataPath), 'utf8'));
  const validate = ajv.compile(schema);

  if (validate(data)) {
    console.log(`VALID   ${dataPath}`);
  } else {
    failed = true;
    console.error(`INVALID ${dataPath}`);
    for (const error of validate.errors || []) {
      console.error(`  ${error.instancePath || '/'} ${error.message}`);
    }
  }
}

process.exit(failed ? 1 : 0);
