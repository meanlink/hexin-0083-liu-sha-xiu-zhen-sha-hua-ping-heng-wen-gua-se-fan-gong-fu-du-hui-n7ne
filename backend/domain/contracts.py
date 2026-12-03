from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, model_validator

Code=Annotated[str,Field(min_length=3,max_length=30,pattern=r"^[A-Z0-9]+(?:-[A-Z0-9]+)*$")]
Note=Annotated[str,StringConstraints(strip_whitespace=True,min_length=3,max_length=160)]


class ScratchIn(BaseModel):
    reference: Code
    bottle_code: Code
    layer_no: int=Field(ge=1,le=8)
    x_begin: int=Field(ge=0,le=86)
    x_end: int=Field(ge=4,le=90)
    strength: int=Field(ge=2,le=40)
    repeats: int=Field(ge=1,le=5)

    @model_validator(mode="after")
    def local_span(self):
        if not 4<=self.x_end-self.x_begin<=40:
            raise ValueError("A local horizontal stripe spans 4–40 mm")
        return self


class CheckIn(BaseModel):
    observed_mm: float=Field(ge=0,le=12,allow_inf_nan=False)
    lower_shade_visible: bool


class ReturnIn(BaseModel):
    rack_code: Code
    note: Note


class WithdrawIn(BaseModel):
    reason: Note | None = None
