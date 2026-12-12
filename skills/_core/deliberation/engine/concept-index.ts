import type { ConceptIndex, StructuralIndex } from './types.js';
export function buildConceptIndex(source:string,index:StructuralIndex):ConceptIndex {
	// Null-prototype maps: a document word such as "constructor" or "__proto__" is a key like any other, never an inherited member.
	const terms:Record<string,string[]>=Object.create(null);for(const e of index.entries)for(const t of e.lexicalTerms){(terms[t]??=[]).push(e.entryId)}
	const aliases:Record<string,string[]>=Object.create(null);for(const [k,v] of Object.entries(terms))aliases[k.replace(/[-_]/g,' ')]=v;
	return {terms,aliases};
}
