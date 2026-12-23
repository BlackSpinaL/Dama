from typing import List, Tuple, Optional, Dict, Set

# Representação das peças no tabuleiro 8x8:
#  0: Casa vazia
#  1: Pedra Marfim/Branca (Jogador 1 - sobe de baixo para cima: linha 7 -> 0)
#  2: Dama Marfim/Branca
# -1: Pedra Ébano/Preta (Jogador 2 - desce de cima para baixo: linha 0 -> 7)
# -2: Dama Ébano/Preta

Coord = Tuple[int, int]
MoveStep = Tuple[int, int, int, int, Optional[Coord]]  # (or, oc, dr, dc, captured_coord)


class DamasEngine:
    def __init__(self):
        self.reset()

    def reset(self):
        """
        Inicializa o tabuleiro 8x8 com a grande diagonal escura à esquerda de cada jogador:
        (7, 0) e (0, 7) são casas escuras ((r + c) % 2 == 1).
        """
        self.board: List[List[int]] = [[0 for _ in range(8)] for _ in range(8)]
        for r in range(8):
            for c in range(8):
                if (r + c) % 2 == 1:
                    if r < 3:
                        self.board[r][c] = -1  # 12 Pretas no topo
                    elif r > 4:
                        self.board[r][c] = 1   # 12 Brancas na base

        self.turn: int = 1  # Brancas começam
        self.must_continue_from: Optional[Coord] = None
        self.captured_in_chain: Set[Coord] = set()  # Peças saltadas aguardando remoção no fim do combo
        self.winner: Optional[int] = None  # 1, -1 ou 0 (Empate)
        self.draw_reason: str = ""
        self.move_count: int = 0

        # Contadores para regras oficiais de empate
        self.queen_only_moves: int = 0
        self.endgame_moves: int = 0

    def is_valid_pos(self, r: int, c: int) -> bool:
        return 0 <= r < 8 and 0 <= c < 8

    def is_player_piece(self, piece: int, player: int) -> bool:
        return (player == 1 and piece > 0) or (player == -1 and piece < 0)

    def get_piece_captures(self, r: int, c: int) -> List[MoveStep]:
        """
        Calcula capturas válidas para Pedra (4 diagonais, salto curto)
        e Dama Voadora (4 diagonais, alcance longo antes e depois da peça capturada).
        """
        piece = self.board[r][c]
        if piece == 0:
            return []

        player = 1 if piece > 0 else -1
        is_king = abs(piece) == 2
        directions = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        captures: List[MoveStep] = []

        if not is_king:
            # Pedra captura para frente e para trás (1 casa de salto)
            for dr, dc in directions:
                mid_r, mid_c = r + dr, c + dc
                dest_r, dest_c = r + 2 * dr, c + 2 * dc
                if self.is_valid_pos(dest_r, dest_c):
                    mid_piece = self.board[mid_r][mid_c]
                    dest_piece = self.board[dest_r][dest_c]
                    if (
                        mid_piece != 0
                        and not self.is_player_piece(mid_piece, player)
                        and (mid_r, mid_c) not in self.captured_in_chain
                        and dest_piece == 0
                    ):
                        captures.append((r, c, dest_r, dest_c, (mid_r, mid_c)))
        else:
            # Dama voadora: desliza até achar peça inimiga e pode pousar em qualquer casa livre atrás dela
            for dr, dc in directions:
                step = 1
                enemy_coord: Optional[Coord] = None
                while True:
                    curr_r, curr_c = r + step * dr, c + step * dc
                    if not self.is_valid_pos(curr_r, curr_c):
                        break

                    curr_piece = self.board[curr_r][curr_c]

                    if enemy_coord is None:
                        if curr_piece == 0:
                            step += 1
                            continue
                        elif self.is_player_piece(curr_piece, player):
                            break  # Bloqueada por peça própria
                        else:
                            if (curr_r, curr_c) in self.captured_in_chain:
                                break  # Não pode capturar a mesma peça duas vezes
                            enemy_coord = (curr_r, curr_c)
                            step += 1
                            continue
                    else:
                        if curr_piece == 0:
                            captures.append((r, c, curr_r, curr_c, enemy_coord))
                            step += 1
                        else:
                            break  # Duas peças juntas na mesma diagonal bloqueiam a passagem

        return captures
