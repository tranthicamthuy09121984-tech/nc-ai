\# @nc-ai/techai



SDK và công cụ CLI nhẹ, đa nền tảng cho Node.js, Deno và Bun.



\## Cài đặt SDK



\- \*\*Deno:\*\* `deno add jsr:@nc-ai/techai`

\- \*\*Bun:\*\* `bunx jsr add @nc-ai/techai`

\- \*\*Node.js:\*\* `npx jsr add @nc-ai/techai`



\## Sử dụng nhanh



```ts

import { createTechAI } from "@nc-ai/techai";



const ai = createTechAI({ name: "NguyezCodex" });

console.log(ai.greet());

