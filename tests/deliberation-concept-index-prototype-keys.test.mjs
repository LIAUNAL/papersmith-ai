// A document word that names an Object.prototype member ("constructor",
// "__proto__", "hasOwnProperty") must index like any other word.
//
// The defect this file pins (reproduced on 0.91.0): the concept index was a
// plain object, so `terms["constructor"]` returned the inherited function,
// `??=` left it in place, and `.push` threw "terms[t].push is not a function".
// Every RESOLVE_TARGET on such a document blocked with that message, and an
// adoption wrote the revision without its state or receipt.
// Every fixture is generic; no document here belongs to a paper.
import assert from 'node:assert/strict';
import { mkdir, mkdtemp } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';

const engineDir = path.resolve('skills/_core/deliberation/engine');
const { createJiti } = await import('jiti');
const jiti = createJiti(import.meta.url);
const workspaceModule = await jiti.import(path.join(engineDir, 'proposal-workspace.ts'));
const v2 = await jiti.import(path.join(engineDir, 'exports.ts'));
const { buildConceptIndex } = await jiti.import(path.join(engineDir, 'concept-index.ts'));

const FILENAME = 'research-concept-r01.md';
const DOC = [
	'# Title', '', 'Every constructor argument is listed; hasOwnProperty and __proto__ appear too.', '',
	'## Methods', '', 'The toString of a valueOf.', '',
	'## Discrepancies and unclear points', '', 'Body.', '',
].join('\n');

async function seed(content) {
	const root = await mkdtemp(path.join(os.tmpdir(), 'pp-prototype-keys-'));
	await mkdir(path.join(root, 'proposals'), { recursive: true });
	await workspaceModule.createProposalWorkspaceTool(root).execute('seed', { action: 'write', resource: 'proposal', slug: 'r01', content });
	return root;
}

test('a heading resolves in a document whose words name Object.prototype members', async () => {
	const root = await seed(DOC);
	const state = await v2.loadDocumentState(root, FILENAME);
	const gate = v2.ambiguityGate(v2.resolveSuccessorTarget(state, '## Discrepancies and unclear points').candidates);
	assert.equal(gate.blocked, false, gate.question);
	const text = state.documentBytes.subarray(gate.candidate.composite.startByte, gate.candidate.composite.endByte).toString('utf8');
	assert.ok(text.startsWith('## Discrepancies and unclear points'), text);
});

test('the concept index lists the entries of a prototype-named term as an array', () => {
	const index = buildConceptIndex('', { entries: [
		{ entryId: 'a', lexicalTerms: ['constructor', '__proto__', 'hasownproperty'] },
		{ entryId: 'b', lexicalTerms: ['constructor'] },
	] });
	assert.deepEqual(index.terms.constructor, ['a', 'b']);
	assert.deepEqual(index.terms.__proto__, ['a']);
	assert.deepEqual(index.terms.hasownproperty, ['a']);
	assert.deepEqual(index.aliases['  proto  '], ['a']);
	assert.deepEqual(index.aliases.constructor, ['a', 'b']);
});
