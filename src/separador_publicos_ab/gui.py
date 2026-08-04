"""Interface gráfica do Separador de Públicos A/B."""

from __future__ import annotations

import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
import pandas as pd

from .core import ConfiguracaoSeparacao, ResultadoSeparacao, separar_publicos
from .io import carregar_dados, salvar_resultado

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


class SeparadorABApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Separador de Públicos A/B")
        self.geometry("1050x720")
        self.minsize(880, 620)

        self.df: pd.DataFrame | None = None
        self.caminho_arquivo: Path | None = None
        self.resultado: ResultadoSeparacao | None = None
        self.checkboxes_chave: list[tuple[ctk.CTkCheckBox, ctk.StringVar]] = []
        self.checkboxes_sim: list[tuple[ctk.CTkCheckBox, ctk.StringVar]] = []
        self.checkboxes_comp: list[tuple[ctk.CTkCheckBox, ctk.StringVar]] = []
        self._construir_interface()

    def _construir_interface(self) -> None:
        frame_arquivo = ctk.CTkFrame(self)
        frame_arquivo.pack(pady=(15, 5), padx=20, fill="x")
        self.lbl_arquivo = ctk.CTkLabel(frame_arquivo, text="Nenhum arquivo selecionado")
        self.lbl_arquivo.pack(side="left", padx=12, pady=12)
        ctk.CTkButton(
            frame_arquivo,
            text="Resetar",
            command=self._resetar,
            fg_color="gray",
            hover_color="darkgray",
        ).pack(side="right", padx=8, pady=10)
        ctk.CTkButton(frame_arquivo, text="Procurar...", command=self._selecionar_arquivo).pack(
            side="right", padx=8, pady=10
        )

        frame_parametros = ctk.CTkFrame(self)
        frame_parametros.pack(pady=5, padx=20, fill="x")
        ctk.CTkLabel(frame_parametros, text="Proporção A (%):").pack(side="left", padx=(12, 4))
        self.entry_a = self._criar_entry(frame_parametros, "50")
        ctk.CTkLabel(frame_parametros, text="Proporção B (%):").pack(side="left", padx=(12, 4))
        self.entry_b = self._criar_entry(frame_parametros, "50")
        ctk.CTkLabel(frame_parametros, text="Semente:").pack(side="left", padx=(20, 4))
        self.entry_semente = self._criar_entry(frame_parametros, "42", largura=90)
        ctk.CTkLabel(
            frame_parametros,
            text="Mesma semente = mesma divisão",
            text_color="gray60",
        ).pack(side="left", padx=12)

        frame_vars = ctk.CTkFrame(self)
        frame_vars.pack(pady=5, padx=20, fill="both", expand=True)
        self.frame_chaves = ctk.CTkScrollableFrame(frame_vars, label_text="Variáveis chave (IDs)")
        self.frame_chaves.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self.frame_sim = ctk.CTkScrollableFrame(frame_vars, label_text="Variáveis de similaridade")
        self.frame_sim.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self.frame_comp = ctk.CTkScrollableFrame(
            frame_vars, label_text="Comparabilidade (igualdade)"
        )
        self.frame_comp.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        frame_exec = ctk.CTkFrame(self, fg_color="transparent")
        frame_exec.pack(pady=(5, 15), padx=20, fill="x")
        self.progress_bar = ctk.CTkProgressBar(frame_exec, mode="indeterminate")
        self.progress_bar.pack(pady=5, fill="x")
        self.progress_bar.pack_forget()
        self.lbl_status = ctk.CTkLabel(frame_exec, text="")
        self.lbl_status.pack()
        self.btn_executar = ctk.CTkButton(
            frame_exec,
            text="Separar Públicos e Exportar",
            height=48,
            command=self._iniciar_processamento,
        )
        self.btn_executar.pack(pady=8, fill="x")

    @staticmethod
    def _criar_entry(pai: ctk.CTkFrame, valor: str, largura: int = 70) -> ctk.CTkEntry:
        entry = ctk.CTkEntry(pai, width=largura)
        entry.insert(0, valor)
        entry.pack(side="left", padx=4, pady=12)
        return entry

    def _limpar_checkboxes(self) -> None:
        for checkbox, _ in self.checkboxes_chave + self.checkboxes_sim + self.checkboxes_comp:
            checkbox.destroy()
        self.checkboxes_chave.clear()
        self.checkboxes_sim.clear()
        self.checkboxes_comp.clear()

    def _resetar(self) -> None:
        self.df = None
        self.caminho_arquivo = None
        self.resultado = None
        self.lbl_arquivo.configure(text="Nenhum arquivo selecionado")
        entradas_padrao = (
            (self.entry_a, "50"),
            (self.entry_b, "50"),
            (self.entry_semente, "42"),
        )
        for entry, valor in entradas_padrao:
            entry.delete(0, "end")
            entry.insert(0, valor)
        self.lbl_status.configure(text="")
        self._limpar_checkboxes()

    def _selecionar_arquivo(self) -> None:
        caminho = filedialog.askopenfilename(
            filetypes=[
                ("Arquivos suportados", "*.xlsx *.csv *.txt"),
                ("Excel", "*.xlsx"),
                ("CSV", "*.csv"),
                ("Texto", "*.txt"),
            ]
        )
        if not caminho:
            return
        try:
            self.caminho_arquivo = Path(caminho)
            self.df = carregar_dados(self.caminho_arquivo)
            self.lbl_arquivo.configure(text=self.caminho_arquivo.name)
            self._atualizar_variaveis()
            self.lbl_status.configure(
                text=f"{len(self.df):,} linhas carregadas.", text_color="blue"
            )
        except Exception as erro:
            messagebox.showerror("Erro de leitura", f"Erro ao carregar o arquivo:\n{erro}")

    def _atualizar_variaveis(self) -> None:
        self._limpar_checkboxes()
        if self.df is None:
            return
        for coluna_original in self.df.columns:
            coluna = str(coluna_original)
            for frame, lista in (
                (self.frame_chaves, self.checkboxes_chave),
                (self.frame_sim, self.checkboxes_sim),
                (self.frame_comp, self.checkboxes_comp),
            ):
                variavel = ctk.StringVar(value="")
                checkbox = ctk.CTkCheckBox(
                    frame,
                    text=coluna,
                    variable=variavel,
                    onvalue=coluna,
                    offvalue="",
                )
                checkbox.pack(anchor="w", pady=2, padx=5)
                lista.append((checkbox, variavel))

    @staticmethod
    def _selecionadas(
        checkboxes: list[tuple[ctk.CTkCheckBox, ctk.StringVar]],
    ) -> list[str]:
        return [variavel.get() for _, variavel in checkboxes if variavel.get()]

    def _obter_configuracao(self) -> ConfiguracaoSeparacao:
        try:
            percentual_a = float(self.entry_a.get().replace(",", "."))
            percentual_b = float(self.entry_b.get().replace(",", "."))
            semente = int(self.entry_semente.get())
        except ValueError as erro:
            raise ValueError("Percentuais e semente devem ser números válidos.") from erro
        return ConfiguracaoSeparacao(
            colunas_chave=self._selecionadas(self.checkboxes_chave),
            colunas_similaridade=self._selecionadas(self.checkboxes_sim),
            colunas_comparabilidade=self._selecionadas(self.checkboxes_comp),
            percentual_a=percentual_a,
            percentual_b=percentual_b,
            semente=semente,
        )

    def _iniciar_processamento(self) -> None:
        if self.df is None:
            messagebox.showwarning("Aviso", "Selecione um arquivo primeiro.")
            return
        try:
            config = self._obter_configuracao()
        except ValueError as erro:
            messagebox.showerror("Parâmetros inválidos", str(erro))
            return

        self.btn_executar.configure(state="disabled")
        self.progress_bar.pack(pady=5, fill="x")
        self.progress_bar.start()
        self.lbl_status.configure(text="Separando e pareando os públicos...", text_color="orange")
        threading.Thread(
            target=self._processar_em_segundo_plano,
            args=(self.df.copy(), config),
            daemon=True,
        ).start()

    def _processar_em_segundo_plano(self, df: pd.DataFrame, config: ConfiguracaoSeparacao) -> None:
        try:
            resultado = separar_publicos(df, config)
            self.after(0, self._finalizar_processamento, resultado)
        except Exception as erro:
            self.after(0, self._mostrar_erro, str(erro))

    def _restaurar_interface(self) -> None:
        self.progress_bar.stop()
        self.progress_bar.pack_forget()
        self.btn_executar.configure(state="normal")

    def _finalizar_processamento(self, resultado: ResultadoSeparacao) -> None:
        self._restaurar_interface()
        self.resultado = resultado
        self.lbl_status.configure(
            text="Processamento concluído. Selecione onde salvar.", text_color="green"
        )
        caminho = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile="publicos_ab.xlsx",
        )
        if not caminho:
            self.lbl_status.configure(text="Exportação cancelada.", text_color="gray60")
            return
        try:
            salvar_resultado(caminho, resultado)
            self.lbl_status.configure(text="Arquivo salvo com sucesso.", text_color="blue")
            messagebox.showinfo("Sucesso", "Públicos separados e exportados com sucesso!")
        except Exception as erro:
            self._mostrar_erro(f"Falha ao salvar o arquivo: {erro}")

    def _mostrar_erro(self, mensagem: str) -> None:
        self._restaurar_interface()
        self.lbl_status.configure(text="Falha no processamento.", text_color="red")
        messagebox.showerror("Erro", mensagem)


def main() -> None:
    app = SeparadorABApp()
    app.mainloop()


if __name__ == "__main__":
    main()
