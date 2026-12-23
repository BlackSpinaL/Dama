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
# 2. CSS NATIVO DO TABULEIRO DE MADEIRA (IGUAL À FOTO) E PEÇAS GRANDES
# =====================================================================
st.markdown(
    """
    <style>
    /* Moldura externa de madeira nobre castanho-dourada envolvendo o container do tabuleiro */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) {
        background: linear-gradient(135deg, #8B5A2B 0%, #B8860B 25%, #6B4226 50%, #A67B5B 75%, #5C3A21 100%) !important;
        padding: 18px !important;
        border-radius: 10px !important;
        border: 4px solid #3E220F !important;
        box-shadow: 0 14px 32px rgba(0, 0, 0, 0.65), inset 0 0 10px rgba(0, 0, 0, 0.8) !important;
        max-width: 530px !important;
        margin: 0 auto !important;
    }

    /* Remove qualquer espaço entre linhas e colunas dentro da moldura */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) div[data-testid="stVerticalBlock"] {
        gap: 0px !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) div[data-testid="stHorizontalBlock"] {
        gap: 0px !important;
        margin: 0px !important;
        display: flex !important;
        flex-wrap: nowrap !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) div[data-testid="column"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) div[data-testid="stColumn"] {
        padding: 0px !important;
        min-width: 12.5% !important;
        width: 12.5% !important;
        flex: 1 1 12.5% !important;
    }

    /* Casa Clara (Marfim / Amarelo-Palha da foto) */
    .light-wood-square {
        width: 100%;
        aspect-ratio: 1 / 1;
        height: 58px;
        background: linear-gradient(145deg, #F0D27A, #D9B14A);
        box-sizing: border-box;
        margin: 0;
        padding: 0;
    }

    /* Casa Escura (Mogno Profundo da foto) */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) button {
        width: 100% !important;
        height: 58px !important;
        min-height: 58px !important;
        max-height: 58px !important;
        padding: 0 !important;
        margin: 0 !important;
        border-radius: 0px !important;
        border: none !important;
        box-shadow: none !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        box-sizing: border-box !important;
    }

    /* Fundo Mogno da casa escura (mesmo quando desabilitado no turno do oponente!) */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) button[kind="secondary"],
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) button[kind="secondary"]:disabled {
        background: linear-gradient(145deg, #522813, #3B1A0A) !important;
        opacity: 1 !important;
    }

    /* Casa de destino válido destacada em verde esmeralda */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) button[kind="primary"] {
        background: radial-gradient(circle, #43A047 30%, #2B1206 95%) !important;
        box-shadow: inset 0 0 12px #A5D6A7 !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) button:hover:not(:disabled) {
        filter: brightness(1.18);
        box-shadow: inset 0 0 10px #FFD700 !important;
    }

    /* Tamanho grande das peças e texto dentro do botão */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) button p {
        font-size: 36px !important;
        line-height: 1 !important;
        margin: 0 !important;
        padding: 0 !important;
        filter: drop-shadow(0px 3px 3px rgba(0, 0, 0, 0.75));
    }

    /* Peça Marfim Clara (Jogador 1) */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) button[aria-label*="MARFIM"] p {
        color: #F7DC88 !important;
        text-shadow: 0 0 2px #5C3A21, 0 2px 4px #000000 !important;
    }

    /* Peça Ébano Escura (Jogador 2) */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) button[aria-label*="EBANO"] p {
        color: #140A05 !important;
        -webkit-text-stroke: 1.5px #C89D54 !important;
        text-shadow: 0 2px 4px #000000 !important;
    }

    /* Peça selecionada ganha brilho dourado */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.light-wood-square) button[aria-label*="SEL"] {
        box-shadow: inset 0 0 14px 3px #FFD700 !important;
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


def get_piece_display(piece: int, is_selected: bool, is_captured_pending: bool) -> str:
    """Retorna símbolos grandes estilizados via CSS para combinar com madeira marfim e mogno."""
    if is_captured_pending:
        return "✖"
    symbols = {
        1: "◉",   # Pedra Marfim torneada (com anel interno)
        2: "♛",   # Dama Marfim coroada
        -1: "◉",  # Pedra Ébano torneada (com borda dourada via CSS)
        -2: "♛",  # Dama Ébano coroada
        0: " ",
    }
    return symbols.get(piece, " ")


def get_piece_tag(piece: int, is_selected: bool) -> str:
    """Gera identificador no help/aria-label para o CSS colorir cada peça."""
    tag = ""
    if piece > 0:
        tag = "MARFIM"
    elif piece < 0:
        tag = "EBANO"
    if is_selected:
        tag += " SEL"
    return tag.strip()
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
    s1.metric(f"🟡 Marfim ({p1_name})", f"{score['white']} peças")
    s2.metric(f"⚫ Ébano ({p2_name})", f"{score['black']} peças")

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

    # Perspectiva do jogador (grande diagonal escura sempre à esquerda de quem joga)
    row_order = range(8) if my_side == 1 else range(7, -1, -1)
    col_order = range(8) if my_side == 1 else range(7, -1, -1)

    # Container com borda nativa: o CSS transforma este container na moldura de madeira da foto
    with st.container(border=True):
        for r in row_order:
            cols = st.columns(8)
            for idx, c in enumerate(col_order):
                with cols[idx]:
                    # Casas claras (marfim)
                    if (r + c) % 2 == 0:
                        st.markdown('<div class="light-wood-square"></div>', unsafe_allow_html=True)
                        continue

                    piece = engine.board[r][c]
                    is_selected = st.session_state.selected_pos == (r, c)
                    is_valid_dest = (r, c) in valid_destinations
                    is_captured_pending = (r, c) in engine.captured_in_chain

                    label = "•" if is_valid_dest else get_piece_display(piece, is_selected, is_captured_pending)
                    btn_type = "primary" if is_valid_dest else "secondary"
                    piece_tag = get_piece_tag(piece, is_selected)

                    disabled = (
                        room["players"][-1] is None
                        or engine.turn != my_side
                        or engine.winner is not None
                    )

                    if st.button(
                        label,
                        key=f"sq_{r}_{c}_{engine.move_count}",
                        type=btn_type,
                        disabled=disabled,
                        help=piece_tag if piece_tag else None,
                    ):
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

    if engine.winner is not None:
        st.divider()
        if st.button("🔄 Nova Partida (Revanche)", type="primary", use_container_width=True):
            with room["lock"]:
                engine.reset()
                st.session_state.selected_pos = None
                st.rerun()

render_game_board()
