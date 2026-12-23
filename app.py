import streamlit as st
import threading
import random
import string
from typing import Dict, Any
from game_logic import DamasEngine

st.set_page_config(
    page_title="Damas Clássico de Madeira - Multiplayer",
    page_icon="🪵",
    layout="centered",
)

# =====================================================================
# 1. GERENCIADOR DE SALAS GLOBAL EM MEMÓRIA (@st.cache_resource)
# =====================================================================
class RoomManager:
    def __init__(self):
        self.rooms: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.Lock()

    def generate_code(self) -> str:
        while True:
            code = "".join(random.choices(string.ascii_uppercase + string.digits, k=5))
            if code not in self.rooms:
                return code

    def create_room(self, player_name: str) -> str:
        with self.lock:
            code = self.generate_code()
            self.rooms[code] = {
                "engine": DamasEngine(),
                "players": {1: player_name, -1: None},
                "lock": threading.Lock(),
            }
            return code

    def join_room(self, code: str, player_name: str) -> tuple[bool, int, str]:
        code = code.strip().upper()
        with self.lock:
            if code not in self.rooms:
                return False, 0, "Sala não encontrada."
            room = self.rooms[code]
            if room["players"][-1] is None:
                room["players"][-1] = player_name
                return True, -1, "Conectado com as Peças Escuras (Ébano)!"
            return False, 0, "Esta sala já está cheia."

    def get_room(self, code: str) -> Dict[str, Any] | None:
        return self.rooms.get(code)


@st.cache_resource
def get_room_manager() -> RoomManager:
    return RoomManager()


manager = get_room_manager()

# =====================================================================
# 2. ESTILIZAÇÃO DO TABULEIRO DE MADEIRA (IDÊNTICO À FOTO) E PEÇAS
# =====================================================================
st.markdown(
    """
    <style>
    /* Moldura externa de madeira nobre castanho-dourada */
    .wood-frame {
        background: linear-gradient(135deg, #8B5A2B 0%, #B8860B 25%, #6B4226 50%, #A67B5B 75%, #5C3A21 100%);
        padding: 16px;
        border-radius: 10px;
        box-shadow: 0 12px 28px rgba(0, 0, 0, 0.55), inset 0 0 8px rgba(0, 0, 0, 0.7);
        border: 3px solid #3E220F;
        max-width: 520px;
        margin: 0 auto;
    }

    /* Zera espaçamentos entre colunas do tabuleiro para unir as casas de madeira */
    .wood-frame div[data-testid="stHorizontalBlock"] {
        gap: 0px !important;
        margin-bottom: 0px !important;
    }
    .wood-frame div[data-testid="column"] {
        padding: 0px !important;
    }

    /* Casa Clara (Marfim / Amarelo-Palha da foto) */
    .light-wood-square {
        width: 100%;
        aspect-ratio: 1 / 1;
        min-height: 54px;
        background: linear-gradient(145deg, #EDD07D, #DFB958);
        border: 0.5px solid rgba(92, 58, 33, 0.25);
        box-sizing: border-box;
    }

    /* Casa Escura (Mogno / Castanho Escuro da foto) via botão */
    .wood-frame button {
        width: 100% !important;
        aspect-ratio: 1 / 1 !important;
        min-height: 54px !important;
        padding: 0 !important;
        margin: 0 !important;
        border-radius: 0px !important;
        font-size: 28px !important;
        line-height: 1 !important;
        border: 0.5px solid rgba(30, 14, 5, 0.4) !important;
        box-sizing: border-box !important;
        transition: filter 0.12s ease, transform 0.1s ease !important;
    }

    /* Casa escura normal */
    .wood-frame button[kind="secondary"] {
        background: linear-gradient(145deg, #542A14, #3E1D0C) !important;
        color: #FFF8DC !important;
    }

    /* Casa de destino válido destacada com brilho verde-esmeralda translúcido */
    .wood-frame button[kind="primary"] {
        background: radial-gradient(circle, #388E3C 35%, #2E1509 95%) !important;
        border: 2px solid #A5D6A7 !important;
        color: #E8F5E9 !important;
    }

    .wood-frame button:hover:not(:disabled) {
        filter: brightness(1.22);
        box-shadow: inset 0 0 10px #FFD700 !important;
        z-index: 2;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
# =====================================================================
# 3. ESTADO LOCAL DA SESSÃO
# =====================================================================
if "room_code" not in st.session_state:
    st.session_state.room_code = None
if "player_side" not in st.session_state:
    st.session_state.player_side = None
if "player_name" not in st.session_state:
    st.session_state.player_name = ""
if "selected_pos" not in st.session_state:
    st.session_state.selected_pos = None
if "feedback_msg" not in st.session_state:
    st.session_state.feedback_msg = ""

# =====================================================================
# 4. LOBBY DE ACESSO
# =====================================================================
st.title("🪵 Damas Clássico Multiplayer")

if st.session_state.room_code is None:
    st.markdown("Partida online em tempo real seguindo as **Regras Oficiais de Damas**.")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Criar Nova Mesa")
        name_create = st.text_input("Seu apelido", key="name_create", placeholder="Ex: Carlos")
        if st.button("Criar Mesa (Peças Marfim)", type="primary", use_container_width=True):
            if name_create.strip():
                code = manager.create_room(name_create.strip())
                st.session_state.room_code = code
                st.session_state.player_side = 1
                st.session_state.player_name = name_create.strip()
                st.rerun()
            else:
                st.warning("Informe seu apelido.")

    with col2:
        st.subheader("Entrar em Mesa")
        name_join = st.text_input("Seu apelido", key="name_join", placeholder="Ex: Ana")
        code_input = st.text_input("Código da Mesa", key="code_input", placeholder="Ex: B4K9P").upper()
        if st.button("Entrar na Mesa (Peças Ébano)", use_container_width=True):
            if not name_join.strip() or not code_input.strip():
                st.warning("Informe seu apelido e o código da mesa.")
            else:
                ok, side, msg = manager.join_room(code_input, name_join.strip())
                if ok:
                    st.session_state.room_code = code_input.strip()
                    st.session_state.player_side = side
                    st.session_state.player_name = name_join.strip()
                    st.rerun()
                else:
                    st.error(msg)
    st.stop()

# =====================================================================
# 5. SALA DE JOGO EM TEMPO REAL
# =====================================================================
room = manager.get_room(st.session_state.room_code)
if room is None:
    st.error("A mesa foi encerrada.")
    if st.button("Voltar ao Lobby"):
        st.session_state.room_code = None
        st.rerun()
    st.stop()

top_c1, top_c2 = st.columns([3, 1])
with top_c1:
    st.info(f"🔑 **Código da Mesa:** `{st.session_state.room_code}` — Envie este código ao oponente.")
with top_c2:
    if st.button("Sair da Mesa", use_container_width=True):
        st.session_state.room_code = None
        st.session_state.selected_pos = None
        st.rerun()


def get_wood_piece_icon(piece: int, is_selected: bool, is_captured_pending: bool) -> str:
    """Ícones contrastantes combinando com madeira marfim e mogno."""
    if is_captured_pending:
        return "✖️"  # Peça já saltada aguardando remoção ao final do combo
    icons = {
        1: "🟡",   # Peça Marfim / Dourada clara (combina com as casas claras da foto)
        2: "👑",   # Dama Marfim Coroada
        -1: "⚫",  # Peça Ébano / Preta torneada (combina com a moldura escura)
        -2: "♚",   # Dama Ébano Coroada
        0: " ",
    }
    symbol = icons.get(piece, " ")
    return f"✨{symbol}" if is_selected else symbol
@st.fragment(run_every=2)
def render_game_board():
    engine: DamasEngine = room["engine"]
    my_side: int = st.session_state.player_side
    p1_name = room["players"][1] or "Aguardando..."
    p2_name = room["players"][-1] or "Aguardando oponente..."

    if engine.turn == my_side and engine.must_continue_from is not None:
        st.session_state.selected_pos = engine.must_continue_from

    if engine.turn != my_side:
        st.session_state.selected_pos = None

    # Placar e Indicador de Turno
    score = engine.get_score()
    s1, s2, s3 = st.columns(3)
    s1.metric(f"🟡 {p1_name}", f"{score['white']} peças")
    s2.metric(f"⚫ {p2_name}", f"{score['black']} peças")

    if room["players"][-1] is None:
        s3.warning("⏳ Aguardando 2º jogador...")
    elif engine.winner == 0:
        s3.info("🤝 EMPATE!")
    elif engine.winner is not None:
        winner_name = room["players"][engine.winner]
        s3.success(f"🏆 Vitória: {winner_name}!")
    elif engine.turn == my_side:
        s3.success("🟢 SUA VEZ")
    else:
        s3.info("⏳ Vez do oponente...")

    if engine.winner == 0 and engine.draw_reason:
        st.warning(engine.draw_reason)

    if st.session_state.feedback_msg:
        st.toast(st.session_state.feedback_msg)
        st.session_state.feedback_msg = ""

    valid_destinations = []
    if engine.turn == my_side and st.session_state.selected_pos is not None:
        sr, sc = st.session_state.selected_pos
        valid_destinations = engine.get_valid_destinations_for_piece(sr, sc)

    # Perspectiva do jogador (grande diagonal escura sempre à esquerda de quem joga!)
    row_order = range(8) if my_side == 1 else range(7, -1, -1)
    col_order = range(8) if my_side == 1 else range(7, -1, -1)

    st.markdown('<div class="wood-frame">', unsafe_allow_html=True)
    for r in row_order:
        cols = st.columns(8)
        for idx, c in enumerate(col_order):
            with cols[idx]:
                # Casas claras (marfim) não são jogáveis
                if (r + c) % 2 == 0:
                    st.markdown('<div class="light-wood-square"></div>', unsafe_allow_html=True)
                    continue

                piece = engine.board[r][c]
                is_selected = st.session_state.selected_pos == (r, c)
                is_valid_dest = (r, c) in valid_destinations
                is_captured_pending = (r, c) in engine.captured_in_chain

                label = "🟢" if is_valid_dest else get_wood_piece_icon(piece, is_selected, is_captured_pending)
                btn_type = "primary" if is_valid_dest else "secondary"

                disabled = (
                    room["players"][-1] is None
                    or engine.turn != my_side
                    or engine.winner is not None
                )

                if st.button(label, key=f"sq_{r}_{c}_{engine.move_count}", type=btn_type, disabled=disabled):
                    with room["lock"]:
                        if is_valid_dest and st.session_state.selected_pos is not None:
                            orig_r, orig_c = st.session_state.selected_pos
                            success, msg = engine.make_move(my_side, orig_r, orig_c, r, c)
                            st.session_state.feedback_msg = msg
                            if success:
                                st.session_state.selected_pos = engine.must_continue_from
                            st.rerun()

                        elif engine.is_player_piece(piece, my_side):
                            if engine.must_continue_from is not None and (r, c) != engine.must_continue_from:
                                st.session_state.feedback_msg = "Continue a captura múltipla com a mesma peça!"
                            else:
                                st.session_state.selected_pos = (r, c)
                            st.rerun()

                        else:
                            if engine.must_continue_from is None:
                                st.session_state.selected_pos = None
                                st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

    if engine.winner is not None:
        st.divider()
        if st.button("🔄 Nova Partida (Revanche)", type="primary", use_container_width=True):
            with room["lock"]:
                engine.reset()
                st.session_state.selected_pos = None
                st.rerun()


render_game_board()
