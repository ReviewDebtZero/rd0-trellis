import js from '@eslint/js';
import tseslint from 'typescript-eslint';
export default [js.configs.recommended, ...tseslint.configs.recommended.map(c => ({ ...c, files: c.files ?? ['**/*.{ts,tsx,mts,cts,js,jsx,mjs,cjs}'] }))];
