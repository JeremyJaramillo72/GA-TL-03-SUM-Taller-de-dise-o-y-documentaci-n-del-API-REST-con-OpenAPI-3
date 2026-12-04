"""Cuerpos de solicitud y respuesta, iguales a los de api/openapi.yaml."""
from pydantic import BaseModel, ConfigDict, Field

PATRON_CORREO = r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$"


class Solicitud(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)


class LoginRequest(Solicitud):
    correo: str = Field(max_length=254, pattern=PATRON_CORREO)
    contrasena: str = Field(min_length=1, max_length=128, repr=False)
    # Reservado por el contrato; ninguna cuenta tiene todavía segundo factor activo.
    codigoTotp: str = Field(default="", pattern=r"^[0-9]{6}$", repr=False)


class RefreshRequest(Solicitud):
    refreshToken: str = Field(min_length=1, repr=False)


class TokenResponse(BaseModel):
    accessToken: str
    refreshToken: str
    tokenType: str = "Bearer"
    expiresIn: int
