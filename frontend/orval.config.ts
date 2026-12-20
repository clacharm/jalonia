import { defineConfig } from "orval";

// Client API généré depuis le schéma drf-spectacular (../openapi.yaml).
// Régénération : ../scripts/export-openapi.sh (la CI vérifie qu'il est à jour).
export default defineConfig({
  jalonia: {
    input: { target: "../openapi.yaml" },
    output: {
      mode: "tags-split",
      target: "src/lib/api/generated/endpoints",
      schemas: "src/lib/api/generated/model",
      client: "react-query",
      httpClient: "axios",
      clean: true,
      override: {
        mutator: { path: "src/lib/http.ts", name: "apiClient" },
        query: { useQuery: true },
      },
    },
  },
});
