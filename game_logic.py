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
                                def get_piece_simple_moves(self, r: int, c: int) -> List[MoveStep]:
        """Movimentos simples sem captura: Pedra anda 1 casa para frente; Dama voa nas 4 diagonais."""
        piece = self.board[r][c]
        if piece == 0:
            return []

        player = 1 if piece > 0 else -1
        is_king = abs(piece) == 2
        moves: List[MoveStep] = []

        if not is_king:
            directions = [(-1, -1), (-1, 1)] if player == 1 else [(1, -1), (1, 1)]
            for dr, dc in directions:
                dest_r, dest_c = r + dr, c + dc
                if self.is_valid_pos(dest_r, dest_c) and self.board[dest_r][dest_c] == 0:
                    moves.append((r, c, dest_r, dest_c, None))
        else:
            directions = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
            for dr, dc in directions:
                step = 1
                while True:
                    dest_r, dest_c = r + step * dr, c + step * dc
                    if not self.is_valid_pos(dest_r, dest_c) or self.board[dest_r][dest_c] != 0:
                        break
                    moves.append((r, c, dest_r, dest_c, None))
                    step += 1

        return moves

    def get_all_valid_moves(self, player: int) -> List[MoveStep]:
        """Retorna todos os lances legais (captura obrigatória, sem lei da maioria)."""
        if self.winner is not None:
            return []

        if self.must_continue_from is not None:
            r, c = self.must_continue_from
            return self.get_piece_captures(r, c)

        all_captures: List[MoveStep] = []
        all_simple: List[MoveStep] = []

        for r in range(8):
            for c in range(8):
                piece = self.board[r][c]
                if self.is_player_piece(piece, player):
                    all_captures.extend(self.get_piece_captures(r, c))
                    if not all_captures:
                        all_simple.extend(self.get_piece_simple_moves(r, c))

        return all_captures if all_captures else all_simple

    def get_valid_destinations_for_piece(self, r: int, c: int) -> List[Coord]:
        valid_moves = self.get_all_valid_moves(self.turn)
        return [(dr, dc) for (or_, oc, dr, dc, _) in valid_moves if or_ == r and oc == c]

    def _check_draw_conditions(self):
        """Verifica as regras oficiais de empate por contagem de lances."""
        if self.queen_only_moves >= 20:
            self.winner = 0
            self.draw_reason = "Empate: 20 lances sucessivos de Damas sem captura ou movimento de pedra."
            return

        w_p = sum(1 for r in self.board for x in r if x == 1)
        w_d = sum(1 for r in self.board for x in r if x == 2)
        b_p = sum(1 for r in self.board for x in r if x == -1)
        b_d = sum(1 for r in self.board for x in r if x == -2)

        configs = [
            (w_d == 2 and w_p == 0 and b_d == 2 and b_p == 0),  # 2D vs 2D
            (w_d == 2 and w_p == 0 and b_d == 1 and b_p == 0),  # 2D vs 1D
            (b_d == 2 and b_p == 0 and w_d == 1 and w_p == 0),
            (w_d == 2 and w_p == 0 and b_d == 1 and b_p == 1),  # 2D vs 1D + 1P
            (b_d == 2 and b_p == 0 and w_d == 1 and w_p == 1),
            (w_d == 1 and w_p == 0 and b_d == 1 and b_p == 0),  # 1D vs 1D
            (w_d == 1 and w_p == 0 and b_d == 1 and b_p == 1),  # 1D vs 1D + 1P
            (b_d == 1 and b_p == 0 and w_d == 1 and w_p == 1),
        ]

        if any(configs):
            self.endgame_moves += 1
            if self.endgame_moves >= 5:
                self.winner = 0
                self.draw_reason = "Empate técnico: limite de 5 lances atingido neste final."
        else:
            self.endgame_moves = 0

    def make_move(self, player: int, orig_r: int, orig_c: int, dest_r: int, dest_c: int) -> Tuple[bool, str]:
        if self.winner is not None:
            return False, "A partida já foi encerrada."
        if player != self.turn:
            return False, "Aguarde o seu turno."

        valid_moves = self.get_all_valid_moves(player)
        chosen_move = next(
            (m for m in valid_moves if m[0] == orig_r and m[1] == orig_c and m[2] == dest_r and m[3] == dest_c),
            None,
        )

        if chosen_move is None:
            if any(m[4] is not None for m in valid_moves):
                return False, "Captura obrigatória! Selecione uma peça que possa capturar."
            return False, "Movimento inválido."

        _, _, _, _, captured_coord = chosen_move
        piece = self.board[orig_r][orig_c]
        is_king = abs(piece) == 2

        self.board[orig_r][orig_c] = 0
        self.board[dest_r][dest_c] = piece

        if captured_coord is not None:
            self.captured_in_chain.add(captured_coord)
            further_captures = self.get_piece_captures(dest_r, dest_c)

            if further_captures:
                self.must_continue_from = (dest_r, dest_c)
                self.move_count += 1
                return True, "Captura múltipla! Continue capturando com a mesma peça."

            # Fim da cadeia: remove todas as peças capturadas do tabuleiro
            for cr, cc in self.captured_in_chain:
                self.board[cr][cc] = 0
            self.captured_in_chain.clear()
            self.must_continue_from = None
            self.queen_only_moves = 0
        else:
            self.must_continue_from = None
            if is_king:
                self.queen_only_moves += 1
            else:
                self.queen_only_moves = 0

        # Coroação ocorre somente se a pedra TERMINAR o lance na oitava linha
        if piece == 1 and dest_r == 0:
            self.board[dest_r][dest_c] = 2
        elif piece == -1 and dest_r == 7:
            self.board[dest_r][dest_c] = -2

        self.turn = -self.turn
        self.move_count += 1

        next_moves = self.get_all_valid_moves(self.turn)
        if not next_moves:
            self.winner = player
            return True, "Fim de jogo!"

        self._check_draw_conditions()
        return True, "Jogada realizada."

    def get_score(self) -> Dict[str, int]:
        white = sum(1 for r in self.board for cell in r if cell > 0)
        black = sum(1 for r in self.board for cell in r if cell < 0)
        return {"white": white, "black": black}

                            break  # Duas peças juntas na mesma diagonal bloqueiam a passagem

        return captures
