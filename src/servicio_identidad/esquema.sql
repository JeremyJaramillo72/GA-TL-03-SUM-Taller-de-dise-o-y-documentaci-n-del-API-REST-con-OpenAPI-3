-- bd_identidad: base exclusiva de servicio-identidad (ADR-003)
CREATE TABLE IF NOT EXISTS cuentas (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    correo          TEXT NOT NULL UNIQUE CHECK (correo = lower(correo)),
    contrasena_hash TEXT NOT NULL,
    rol             TEXT NOT NULL CHECK (rol IN ('GRADUADO', 'EMPRESA', 'ADMIN')),
    activa          BOOLEAN NOT NULL DEFAULT TRUE,
    creada_en       TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Solo se guarda el SHA-256 del refresh token. 'familia' agrupa las rotaciones
-- de un mismo inicio de sesión para revocarlas juntas si se detecta reutilización.
CREATE TABLE IF NOT EXISTS refresh_tokens (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cuenta_id  UUID NOT NULL REFERENCES cuentas (id) ON DELETE CASCADE,
    familia    UUID NOT NULL,
    token_hash TEXT NOT NULL UNIQUE,
    expira_en  TIMESTAMPTZ NOT NULL,
    revocado_en TIMESTAMPTZ,
    creado_en  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_refresh_tokens_familia ON refresh_tokens (familia);
