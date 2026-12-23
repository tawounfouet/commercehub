import uuid

import pytest
from hypothesis import given
from hypothesis import strategies as st

from commercehub.modules.cart.public import CartId, CartLineId
from commercehub.modules.catalog.public import ProductId, VariantId
from commercehub.modules.order.public import OrderId, OrderLineId
from commercehub.modules.payment.public import PaymentId
from commercehub.modules.pricing.public import PriceId
from commercehub.shared.ids import (
    ALPHABET,
    ENCODED_LENGTH,
    EntityId,
    InvalidId,
    decode,
    encode,
    registered_prefixes,
)

# --- Encodage ------------------------------------------------------------------------


def test_encodage_de_valeurs_connues() -> None:
    assert encode(uuid.UUID(int=0)) == "0" * 26
    assert encode(uuid.UUID(int=31)) == "0" * 25 + "z"
    assert encode(uuid.UUID(int=2**128 - 1)) == "7" + "z" * 25


@pytest.mark.parametrize(
    "texte",
    [
        "0" * 25,  # trop court
        "0" * 27,  # trop long
        "0" * 25 + "i",  # lettre exclue du base32 de Crockford
        "0" * 25 + "Z",  # majuscule : une seule forme canonique, en minuscules
        "8" + "0" * 25,  # dépasse 128 bits
    ],
)
def test_decodage_refuse_les_formes_non_canoniques(texte: str) -> None:
    with pytest.raises(InvalidId):
        decode(texte)


@given(st.uuids())
def test_propriete_aller_retour_uuid_texte_uuid(valeur: uuid.UUID) -> None:
    texte = encode(valeur)

    assert len(texte) == ENCODED_LENGTH
    assert set(texte) <= set(ALPHABET)
    assert decode(texte) == valeur


@given(st.uuids(), st.uuids())
def test_propriete_l_encodage_garde_l_ordre(a: uuid.UUID, b: uuid.UUID) -> None:
    assert (encode(a) < encode(b)) == (a.int < b.int)


# --- Identifiants typés ------------------------------------------------------------


def test_un_nouvel_identifiant_est_un_uuid_v7() -> None:
    identifiant = ProductId.new()

    assert identifiant.value.version == 7
    assert str(identifiant).startswith("prod_")
    assert len(str(identifiant)) == len("prod_") + 26


def test_aller_retour_par_la_forme_de_l_api() -> None:
    identifiant = OrderId.new()

    assert OrderId.parse(str(identifiant)) == identifiant
    assert repr(identifiant) == f"OrderId('{identifiant}')"


def test_les_identifiants_successifs_se_trient_dans_l_ordre_de_creation() -> None:
    identifiants = [CartId.new() for _ in range(50)]

    assert sorted(identifiants, key=str) == identifiants


def test_deux_types_differents_ne_sont_jamais_egaux() -> None:
    valeur = uuid.uuid7()

    assert ProductId(valeur) != VariantId(valeur)  # type: ignore[comparison-overlap]
    assert ProductId(valeur) == ProductId(valeur)


@pytest.mark.parametrize(
    "texte",
    [
        "ord_01jfk3n6q4cj2t4h8v0p7d9x5e",  # préfixe d'un autre type
        "prod01jfk3n6q4cj2t4h8v0p7d9x5e",  # séparateur manquant
        "prod_",  # partie encodée vide
        "prod_01JFK3N6Q4CJ2T4H8V0P7D9X5E",  # majuscules
        "",
    ],
)
def test_parse_refuse_un_identifiant_invalide(texte: str) -> None:
    with pytest.raises(InvalidId):
        ProductId.parse(texte)


def test_parse_any_retrouve_le_type_d_apres_le_prefixe() -> None:
    identifiant = CartId.new()

    assert EntityId.parse_any(str(identifiant)) == identifiant
    with pytest.raises(InvalidId):
        EntityId.parse_any("inconnu_01jfk3n6q4cj2t4h8v0p7d9x5e")


def test_un_identifiant_exige_un_uuid() -> None:
    with pytest.raises(InvalidId):
        ProductId("01jfk3n6q4cj2t4h8v0p7d9x5e")  # type: ignore[arg-type]


def test_la_base_ne_s_instancie_pas() -> None:
    with pytest.raises(TypeError):
        EntityId(uuid.uuid7())


def test_un_prefixe_ne_peut_servir_qu_une_fois() -> None:
    with pytest.raises(TypeError, match="déjà utilisé par ProductId"):

        class AutreProduitId(EntityId, prefix="prod"):
            pass


@pytest.mark.parametrize("prefixe", ["P", "x", "avec-tiret", "beaucouptroplong"])
def test_un_prefixe_doit_etre_court_et_en_minuscules(prefixe: str) -> None:
    with pytest.raises(TypeError, match="préfixe invalide"):

        class MauvaisId(EntityId, prefix=prefixe):
            pass


def test_les_prefixes_de_n0_sont_declares() -> None:
    # Le registre ne connaît que les types importés : on importe ceux des six modules.
    types_n0 = [ProductId, VariantId, PriceId, CartId, CartLineId, OrderId, OrderLineId, PaymentId]

    prefixes = registered_prefixes()

    assert [t.PREFIX for t in types_n0] == [
        "prod",
        "var",
        "price",
        "cart",
        "cli",
        "ord",
        "oli",
        "pay",
    ]
    for id_type in types_n0:
        assert prefixes[id_type.PREFIX] == id_type.__name__
