from __future__ import annotations

TRANSLATIONS = {
    "en": {
        # ------ Buttons ------
        "portfolio": "📊 Portfolio",
        "history": "📜 History",
        "buy": "➕ Buy",
        "sell": "➖ Sell",
        "settings": "⚙️ Settings",
        "main_menu": "🏠 Main menu",
        "fill_command": "✍️ Fill /{cmd}",
        "last_10": "🕒 Last 10 transactions",
        "full_history": "🪙 Full history by crypto",
        "back_history": "🔙 Back to history",
        "delete_last": "🗑 Delete last transaction",
        "confirm_delete": "🗑 Confirm delete",
        "cancel": "❌ Cancel",
        "change_language": "🌐 Change language",
        "backup": "📦 Backup",
        "factory_reset": "🗑️ Factory reset",
        "back_settings": "🔙 Back to settings",
        "choose_crypto": "🪙 Choose a cryptocurrency:",  # Messages also
        # Admin buttons
        "stats": "📊 Statistics",
        "activity": "📈 User activity chart",
        "backup_db": "🗄️ Download database backup",
        "diagnostics": "🩺 System diagnostics",
        # OCR - transaction
        "confirm": "✅ Confirm",
        "reject": "❌ Reject",

        # ------ Messages ------
        # "access_denied": "Access denied.",
        "settings_title": "⚙️ <b>Settings</b>\n\nChoose an option:",
        "language_title": "🌐 <b>Language settings</b>",
        "current_language": "Your current language: {curr_language}\n\nChoose your language:",
        "portfolio_empty": "📊 Your portfolio is empty.",
        "portfolio_title": "📊 <b>Your portfolio:</b>",
        "holdings": "Holdings:",
        "average_price": "Average buy price:",
        "total_cost": "Total cost:",
        "total_invested": "💰 <b>Total invested:</b>",
        "history_title": "📜 <b>Transaction history</b>",
        "choose_history": "Choose what you want to see:",
        "history_empty": "📜 Transaction history is empty.",
        "delete_choose": "🗑 <b>Choose a transaction to delete</b>\n\nSelect the transaction you want to remove:",
        "language_saved": "✅ <b>Language saved: English 🇬🇧</b>",
        "language_save_error": "⚠️ Could not save the language setting.",

        # ------ Start Menu ------
        "welcome_title": "💼 <b>Crypto Portfolio Manager</b>",
        "welcome_description": "<i>Track your trades, average prices, and holdings in one place.</i>",
        "quick_actions": "<b>Quick Actions:</b>",
        "buy_example": "Log a purchase",
        "sell_example": "Log a sale",
        "portfolio_example": "View holdings & avg. buy prices",
        "history_example": "Check transaction history",
        "settings_example": "Change settings (language, backup, reset)",
        "start_instruction": "👇 <i>Tap a button below or type a command to start:</i>",

        # ------ Transaction history ------
        "quantity_label": "Quantity:",
        "price_per_unit": "Price per unit:",
        "transaction_value": "Transaction value:",
        "showing_recent_transactions": "\n\n<i>Showing the 10 most recent transactions.</i>",
        "no_transactions_for_coin": "📜 No transactions found for {symbol}.",
        "full_history_for_coin": "📜 <b>Full history: {symbol}</b>",
        "remaining_holdings": "🏦 Remaining: {holdings} {symbol}",

        # ------ Transaction delete ------
        "delete_transaction_question": "⚠️ <b>Delete this transaction?</b>\n\n",
        "date_label": "Date:",
        "price_label": "Price:",
        "value_label": "Value:",
        "delete_irreversible": "This action cannot be undone.",
        "transaction_not_found": "⚠️ Transaction not found.",
        "transaction_deleted": "✅ <b>Transaction deleted successfully.</b>",
        "transaction_cannot_delete": "❌ <b>Transaction cannot be deleted.</b>",
        "history_unchanged": "The transaction history has not been changed.",
        "back_recent_history": "🔙 Back to recent history",
        "database_error": "⚠️ <b>Database error.</b>",
        "transaction_delete_failed": "The transaction could not be deleted.",

        # ------ BUY SELL ------
        "place_order": "{emoji} <b>Place a {cmd} order</b>",
        "use_format": "<b>Use:</b> <code>/{cmd} SYMBOL QUANTITY PRICE</code>",
        "example_label": "Example: <code>/{cmd} BTC 0.025 90000</code>",
        "bought_explanation": "<i>(i.e.: you {action} 0.025 BTC at a price of 90,"
                              "000 USDC per 1 BTC)</i>",
        "invalid_command_format": "❌ <b>Invalid /{operation} command format</b>",
        "symbol_empty": "⚠️ Symbol cannot be empty.",
        "invalid_numbers": "⚠️ Quantity and price must be valid numbers.",
        "finite_numbers": "⚠️ Quantity and price must be finite numbers.",
        "greater_than_zero": "⚠️ Quantity and price must be greater than zero.",
        "unknown_transaction_type": "⚠️ Unknown transaction type.",
        "transaction_not_saved": "⚠️ Transaction not saved: {exc}",
        "transaction_saved": "✅ <b>Transaction {transaction_type} for {symbol_esc} saved successfully!</b>",
        "tx_bought": "bought",
        "tx_sold": "sold",
        "action_bought": "Bought",
        "action_sold": "Sold",
        "tx_quantity_for": "{tx_quantity} {symbol_esc} at",
        "type_label": "Type:",
        "total_label": "Total:",
        "actual_portfolio": "📊 Actual portfolio for {symbol_esc}:",
        "average_buy_price": "Average buy price:",
        "database_save_error": "The transaction could not be saved.",

        # ------ Reset user data ------
        "reset_warning": (
            "⚠️ <b>Factory reset</b>\n\n"
            "This will <b>delete</b> your entire transaction history and <b>clear</b> your portfolio.\n\n"
            "<b>This action cannot be undone.</b> Are you sure you want to continue?"
        ),
        "reset_confirm": "🗑️ Yes, delete my data",
        "reset_cancel": "↩️ Cancel",
        "reset_success": "✅ Deleted {count} transactions. Your portfolio has been cleared.",
        "reset_success_empty": "✅ There were no transactions to delete. Your portfolio has been cleared.",
        "reset_error": "❌ An error occurred while resetting your data. Your data may not have been deleted.",

        # ------ Admin panel ------
        "admin_title": "🔐 <b>Admin panel</b>\n\n",
        "admin_example": "Select an administrative option.",
        # - Statistics
        "statistics_title": "📊 <b>Statistics</b>\n\n",
        "total_users_label": "👥 Total users: {total_users}\n",
        "users_w_future_label": "🛠️ Users who used a feature: {users_used_future}\n",
        "active_today_label": "📅 Active today: {active_today_users}\n",
        "new_users_today_label": "🆕 New users today: {new_today}",
        # - Activity chart
        "user_activity_title": "📈 <b>User activity</b> - last 7 days\n\n",
        "user_activity_desc": "🔵 <u>New users</u> - accounts that launched a bot for the first time on a given day.\n"
                              "🟢 <u>Used features</u> - accounts that used at least one feature on a given day.\n"
                              "🔴 <u>Start only</u> - accounts that launched the bot but did not use any of its features that day.\n\n"
                              "📊 <i>The data shows the number of unique Telegram accounts per day.</i>",
        "active_users_label": "Active users",
        "started_bot_label": "Started bot",
        "used_futures_label": "Used features",
        "user_activity_period_label": "User activity - last 7 days",
        "users_label": "Users",
        # - Database backup
        "db_backup_label": "🗄️ Database backup",
        "db_backup_error": "❌ Failed to create or send database backup.",
        # - Diagnostics
        "diagnostics_title": "🩺 <b>System diagnostics</b>\n\n",
        "db_integrity_label": "🗄️ Database integrity: <code>{integrity_status}</code>\n",
        "registered_users_label": "👥 Registered users: <code>{total_users}</code>\n",
        "total_transactions_label": "🧾 Transactions: <code>{total_transactions}</code>\n",
        "db_size_label": "💾 Database size: <code>{size_mb}</code> MB\n",
        "last_activ_label": "🕒 Last activity: <code>{last_activity}</code>",
        "integrity_details_title": "\n\n<b>Integrity details:</b>\n",
        # - - Bot logs
        "show_bot_errors": "📋 Show bot errors",
        "back_to_admin": "🔙 Back to admin panel",
        "bot_errors_title": "📋 Bot errors",
        "no_bot_errors": "✅ No errors found in the log.",
        "log_truncated": "<i>Log entry truncated.</i>",
        "page_label": "Page: {page}/{total_pages}",
        "back_to_diagnostics": "🔙 Back to system diagnostics",

        # OCR / Screenshot transaction confirmation
        "invalid_confirm_label": "Invalid confirmation.",
        "confirm_expired_warning": "This confirmation has expired or was already used.",
        "transaction_rejected": "❌ Transaction rejected.\nNothing was saved.",
        "transaction_not_save": "Could not save the transaction.",
        # - handle_screenshot
        "ocr_working_label": "🧐⏳ Reading transaction data from the image...",
        "empty_text_warning": "⚠️ Couldn't read any text from the image.\nTry sending a clearer screenshot.",
        "empty_tx_data_warning": "⚠️ Couldn't read transaction data from the image.\nTry sending a clear screenshot of the transaction details.",
        "process_img_warning": "❌ Couldn't process this image.\nPlease try another screenshot.",
        "reading_img_error": "❌ An unexpected error occurred while reading the image.",
        # - - Couldn't reliably identify
        "reliably_identity_title": "<b><u>❌📋 Couldn't reliably identify all required transaction data.</u></b>",
        "check_label": "🚨 Check:",
        "tx_type_label": "Type:",
        "tx_unit_price_label": "Unit price:",
        "tx_not_recognized_label": "<u>not recognized</u>",
        "warnings_label": "<b>Warnings:</b>",
        "quantity_placeholder": "QUANTITY",
        "price_placeholder": "PRICE",
        "tx_not_saved_warning": "⚠️ No transaction was saved.",
        "ocr_retry_hint_info": "Please try a clearer screenshot or copy the command below, correct any missing values, and send it as a new message:",
        # - - Data valid
        "valid_identity_title": "<b>📋 Please check the recognized transaction:</b>",
        "total_value_label": "Total value:",
        "proposed_command_label": "Proposed command:",
        "ocr_confirm_label": "Confirm to add this transaction, reject it, or copy the command above and edit it manually.",
        # - - OCR parser errors
        "quantity_ocr_parser_warning": "Could not parse quantity.",
        "unit_price_ocr_parser_warning": "Could not parse unit price.",
        "not_positive_ocr_parser_warning": "Quantity or unit price is not positive.",
        "tx_type_ocr_parser_warning": "Transaction type not recognized.",
        "symbol_ocr_parser_warning": "Cryptocurrency symbol not recognized.",
        "invalid_quant_ocr_parser_warning": "Quantity missing or invalid.",
        "invalid_u_price_ocr_parser_warning": "Unit price missing or invalid.",
        "total_cost_ocr_parser_warning": "Total cost could not be calculated.",
        # Gemini AI - transaction extraction
        "read_with_ai": "🤖 Read with AI",
        "ai_working": "🤖⏳ Analyzing transaction data with AI...",
        "ai_result_title": "<b>🤖 AI transaction proposal:</b>",
        "ai_confirm_label": "Check the proposed values carefully. Confirm to save the transaction or reject it.",
        # 400
        "ai_recognition_error": "❌ AI could not reliably recognize the transaction. Please check the screenshot or enter the values manually.",
        "ai_rate_limit": "⏳ AI request limit reached. Please try again in {retry_after} seconds.",
        "ai_unavailable": "⚠️ AI recognition is currently unavailable.",
        "ai_accept": "✅ Accept AI proposal",
        "ai_reject": "❌ Reject AI proposal",
        "ai_missing_fields": "⚠️ AI could not identify all required fields. No transaction was saved.",
        # 503, 429
        "ai_high_demand": (
            "⏳ AI service is currently experiencing high demand. \n"
            "Please try again in a little while. No transaction was saved."
        ),
        # 504
        "ai_timeout": "⚠️ AI is taking too long to respond. Please try again.",
        "ai_fill_command_hint": "You can use the button below to fill in the command manually and add the transaction.",
        # 500, 502
        "ai_server_error": "⚠️ The AI service failed. Please try again in a moment. No transaction was saved.",
        # 404
        "ai_model_error": "⚠️ AI is unavailable because the configured model was not found. No transaction was saved.",

        # ------ Others ------
        "unknown_option": "Unknown option.",
        "backup_export": "📦 Transaction history export",
        "backup_error": "❌ Could not export transaction history.",
        "backup_empty": "❌📦 <u>No data to export.</u>\n\n<i>Add the first transaction first.</i>",
    },
    "pl": {
        # ------ Buttons ------
        "portfolio": "📊 Portfolio",
        "history": "📜 Historia",
        "buy": "➕ Kup",
        "sell": "➖ Sprzedaj",
        "settings": "⚙️ Ustawienia",
        "main_menu": "🏠 Menu główne",
        "fill_command": "✍️ Wypełnij /{cmd}",
        "last_10": "🕒 Ostatnie 10 transakcji",
        "full_history": "🪙 Pełna historia według kryptowaluty",
        "back_history": "🔙 Powrót do historii",
        "delete_last": "🗑 Usuń ostatnią transakcję",
        "confirm_delete": "🗑 Potwierdź usunięcie",
        "cancel": "❌ Anuluj",
        "change_language": "🌐 Zmień język",
        "backup": "📦 Kopia zapasowa",
        "factory_reset": "🗑️ Reset do ustawień fabrycznych",
        "back_settings": "🔙 Powrót do ustawień",
        "choose_crypto": "🪙 Wybierz kryptowalutę:",
        # Admin buttons
        "stats": "📊 Statystyki",
        "activity": "📈 Wykres aktywności użytkowników",
        "backup_db": "🗄️ Pobierz kopię bazy danych",
        "diagnostics": "🩺 Diagnostyka systemu",
        # OCR - transaction
        "confirm": "✅ Potwierdź",
        "reject": "❌ Odrzuć",

        # ------ Messages ------
        # "access_denied": "Brak dostępu.",
        "settings_title": "⚙️ <b>Ustawienia</b>\n\nWybierz opcję:",
        "language_title": "🌐 <b>Ustawienia języka</b>",
        "current_language": "Aktualny język: {curr_language}\n\nWybierz język:",
        "portfolio_empty": "📊 Twoje portfolio jest puste.",
        "portfolio_title": "📊 <b>Twoje portfolio:</b>",
        "holdings": "Ilość:",
        "average_price": "Średnia cena:",
        "total_cost": "Włożony kapitał:",
        "total_invested": "💰 <b>Łącznie zainwestowano:</b>",
        "history_title": "📜 <b>Historia transakcji</b>",
        "choose_history": "Wybierz, co chcesz zobaczyć:",
        "history_empty": "📜 Historia transakcji jest pusta.",
        "delete_choose": "🗑 <b>Wybierz transakcję do usunięcia</b>\n\nWskaż transakcję, którą chcesz usunąć:",
        "language_saved": "✅ <b>Zapisano język: Polski 🇵🇱</b>",
        "language_save_error": "⚠️ Nie udało się zapisać ustawienia języka.",

        # ------ Start Menu ------
        "welcome_title": "💼 <b>Menedżer portfela krypto</b>",
        "welcome_description": "<i>Śledź transakcje, średnie ceny zakupu i ilość posiadanych kryptowalut w jednym miejscu.</i>",
        "quick_actions": "<b>Szybkie akcje:</b>",
        "buy_example": "Zapisz zakup",
        "sell_example": "Zapisz sprzedaż",
        "portfolio_example": "Zobacz stan portfela i średnie ceny zakupu",
        "history_example": "Sprawdź historię transakcji",
        "settings_example": "Zmień ustawienia (język, backup, reset)",
        "start_instruction": "👇 <i>Kliknij przycisk poniżej lub wpisz komendę, aby rozpocząć:</i>",

        # ------ Transaction history ------
        "quantity_label": "Ilość:",
        "price_per_unit": "Po cenie:",
        "transaction_value": "Wartość transakcji:",
        "showing_recent_transactions": "\n\n<i>Wyświetlono 10 najnowszych transakcji.</i>",
        "no_transactions_for_coin": "📜 Nie znaleziono transakcji dla {symbol}.",
        "full_history_for_coin": "📜 <b>Pełna historia: {symbol}</b>",
        "remaining_holdings": "🏦 Pozostało: {holdings} {symbol}",

        # ------ Transaction delete ------
        "delete_transaction_question": "⚠️ <b>Usunąć tę transakcję?</b>\n\n",
        "date_label": "Data:",
        "price_label": "Cena:",
        "value_label": "Wartość:",
        "delete_irreversible": "Tej operacji nie można cofnąć.",
        "transaction_not_found": "⚠️ Nie znaleziono transakcji.",
        "transaction_deleted": "✅ <b>Transakcja została pomyślnie usunięta.</b>",
        "transaction_cannot_delete": "❌ <b>Nie można usunąć transakcji.</b>",
        "history_unchanged": "Historia transakcji nie została zmieniona.",
        "back_recent_history": "🔙 Powrót do najnowszej historii",
        "database_error": "⚠️ <b>Błąd bazy danych.</b>",
        "transaction_delete_failed": "Nie udało się usunąć transakcji.",

        # ------ BUY SELL ------
        "place_order": "{emoji} <b>Złóż zlecenie {cmd}</b>",
        "use_format": "<b>Użyj:</b> <code>/{cmd} SYMBOL ILOŚĆ CENA</code>",
        "example_label": "Przykład: <code>/{cmd} BTC 0.025 90000</code>",
        "bought_explanation": "<i>(tzn.: {action} 0.025 BTC po cenie 90 000"
                              " USDC za 1 BTC)</i>",
        "invalid_command_format": "❌ <b>Nieprawidłowy format komendy /{operation}</b>",
        "symbol_empty": "⚠️ Symbol nie może być pusty.",
        "invalid_numbers": "⚠️ Ilość i cena muszą być prawidłowymi liczbami.",
        "finite_numbers": "⚠️ Ilość i cena muszą być skończonymi liczbami.",
        "greater_than_zero": "⚠️ Ilość i cena muszą być większe od zera.",
        "unknown_transaction_type": "⚠️ Nieznany typ transakcji.",
        "transaction_not_saved": "⚠️ Nie zapisano transakcji: {exc}",
        "transaction_saved": "✅ <b>Transakcja {transaction_type} dla {symbol_esc} została zapisana!</b>",
        "tx_bought": "kupiono",
        "tx_sold": "sprzedano",
        "action_bought": "Kupiono",
        "action_sold": "Sprzedano",
        "tx_quantity_for": "{tx_quantity} {symbol_esc} po",
        "type_label": "Typ:",
        "total_label": "Razem:",
        "actual_portfolio": "📊 Aktualny stan {symbol_esc}:",
        "average_buy_price": "Średnia cena:",
        "database_save_error": "Nie udało się zapisać transakcji.",

        # ------ Reset user data ------
        "reset_warning": (
            "⚠️ <b>Reset danych</b>\n\n"
            "Ta operacja <b>usunie</b> całą Twoją historię transakcji i <b>wyczyści</b> portfolio.\n\n"
            "<b>Tej operacji nie można cofnąć.</b> Czy na pewno chcesz kontynuować?"
        ),
        "reset_confirm": "🗑️ Tak, usuń moje dane",
        "reset_cancel": "↩️ Anuluj",
        "reset_success": "✅ Usunięto {count} transakcji. Twój portfel został wyczyszczony.",
        "reset_success_empty": "✅ Nie było transakcji do usunięcia. Twój portfel został wyczyszczony.",
        "reset_error": "❌ Wystąpił błąd podczas resetowania danych. Twoje dane mogą nie zostać usunięte.",

        # ------ Admin panel ------
        "admin_title": "🔐 <b>Panel admina</b>\n\n",
        "admin_example": "Wybierz opcję admina.",
        # - Statistics
        "statistics_title": "📊 <b>Statystyki</b>\n\n",
        "total_users_label": "👥 Łączna liczba użytkowników: {total_users}\n",
        "users_w_future_label": "🛠️ Użytkownicy, którzy skorzystali z funkcji: {users_used_future}\n",
        "active_today_label": "📅 Aktywni dzisiaj: {active_today_users}\n",
        "new_users_today_label": "🆕 Nowi użytkownicy dzisiaj: {new_today}",
        # - Activity chart
        "user_activity_title": "📈 <b>Aktywność użytkowników</b> – ostatnie 7 dni\n\n",
        "user_activity_desc": "🔵 <u>New users</u> - konta, które po raz pierwszy uruchomiły bota danego dnia.\n"
                              "🟢 <u>Used features</u> - konta, które skorzystały z co najmniej jednej funkcji danego dnia.\n"
                              "🔴 <u>Start only</u> - konta, które uruchomiły bota, ale nie skorzystały z żadnej funkcji tego dnia.\n\n"
                              "📊 <i>Dane przedstawiają liczbę unikalnych kont Telegram dziennie.</i>",
        "active_users_label": "Aktywni użytkownicy",
        "started_bot_label": "Uruchomiło",
        "used_futures_label": "Użyli funkcji",
        "user_activity_period_label": "Aktywność użytkowników – ostatnie 7 dni",
        "users_label": "Użytkownicy",
        # - Database backup
        "db_backup_label": "🗄️Kopia zapasowa bazy danych",
        "db_backup_error": "❌ Nie udało się utworzyć lub wysłać kopii zapasowej bazy danych.",
        # - Diagnostics
        "diagnostics_title": "🩺 <b>Diagnostyka systemu</b>\n\n",
        "db_integrity_label": "🗄️ Spójność bazy danych: <code>{integrity_status}</code>\n",
        "registered_users_label": "👥 Zarejestrowani użytkownicy: <code>{total_users}</code>\n",
        "total_transactions_label": "🧾 Transakcje: <code>{total_transactions}</code>\n",
        "db_size_label": "💾 Rozmiar bazy danych: <code>{size_mb}</code> MB\n",
        "last_activ_label": "🕒 Ostatnia aktywność: <code>{last_activity}</code>",
        "integrity_details_title": "\n\n<b>Szczegóły spójności:</b>\n",
        # - - Bot logs
        "show_bot_errors": "📋 Pokaż błędy bota",
        "back_to_admin": "🔙 Powrót do panelu administratora",
        "bot_errors_title": "📋 Błędy bota",
        "no_bot_errors": "✅ Nie znaleziono błędów w logach.",
        "log_truncated": "<i>Log skrócony.</i>",
        "page_label": "Strona: {page}/{total_pages}",
        "back_to_diagnostics": "🔙 Powrót do diagnostyki systemu",

        # OCR / Screenshot transaction confirmation
        "invalid_confirm_label": "Nieprawidłowe potwierdzenie.",
        "confirm_expired_warning": "To potwierdzenie wygasło lub zostało już wykonane.",
        "transaction_rejected": "❌ Transakcja odrzucona.\nNic nie zostało zapisane.",
        "transaction_not_save": "Nie udało się zapisać transakcji.",
        # - handle_screenshot
        "ocr_working_label": "🧐⏳ Odczytywanie danych transakcji z obrazu...",
        "empty_text_warning": "⚠️ Nie udało się odczytać tekstu.\nSpróbuj przesłać wyraźniejszy zrzut ekranu.",
        "empty_tx_data_warning": "⚠️ Nie udało się odczytać danych transakcji z obrazu.\nSpróbuj przesłać wyraźny zrzut ekranu ze szczegółami transakcji.",
        "process_img_warning": "❌ Nie udało się przetworzyć obrazu.\nSpróbuj z innym zrzutem ekranu.",
        "reading_img_error": "❌ Podczas odczytywania obrazu wystąpił nieoczekiwany błąd.",
        # - - Couldn't reliably identify
        "reliably_identity_title": "<b><u>❌📋 Nie udało się zgodnie zidentyfikować wszystkich wymaganych danych transakcji.</u></b>",
        "check_label": "🚨 Sprawdź:",
        "tx_type_label": "Typ:",
        "tx_unit_price_label": "Cena:",
        "tx_not_recognized_label": "<u>nierozpoznany</u>",
        "warnings_label": "<b>Ostrzeżenia:</b>",
        "quantity_placeholder": "ILOŚĆ",
        "price_placeholder": "CENA",
        "tx_not_saved_warning": "⚠️ Żadna transakcja nie została zapisana.",
        "ocr_retry_hint_info": "Spróbuj przesłać wyraźniejszy zrzut ekranu lub skopiuj poniższe polecenie, uzupełnij brakujące wartości i wyślij jako nowa wiadomość:",
        # - - Data valid
        "valid_identity_title": "<b>📋 Sprawdź rozpoznaną transakcje:</b>",
        "proposed_command_label": "Proponowana komenda:",
        "ocr_confirm_label": "Potwierdź dodanie transakcji, odrzuć ją lub skopiuj powyższe polecenie i edytuj je ręcznie.",
        # - - OCR parser errors
        "quantity_ocr_parser_warning": "Nie udało się przetworzyć ilości.",
        "unit_price_ocr_parser_warning": "Nie udało się przetworzyć ceny.",
        "not_positive_ocr_parser_warning": "Ilość lub cena nie jest wartością dodatnią.",
        "tx_type_ocr_parser_warning": "Nie rozpoznano typu transakcji.",
        "symbol_ocr_parser_warning": "Nie rozpoznano symbolu kryptowaluty.",
        "invalid_quant_ocr_parser_warning": "Brak lub podano nieprawidłową ilość.",
        "invalid_u_price_ocr_parser_warning": "Brak lub podano nieprawidłową cenę.",
        "total_cost_ocr_parser_warning": "Nie udało się obliczyć wartości.",
        # Gemini AI - transaction extraction
        "read_with_ai": "🤖 Odczytaj z AI",
        "ai_working": "🤖⏳ AI analizuje dane transakcji...",
        "ai_result_title": "<b>🤖 Propozycja transakcji od AI:</b>",
        "ai_confirm_label": "Dokładnie sprawdź proponowane wartości. Potwierdź, aby zapisać transakcję, lub ją odrzuć.",
        # 400
        "ai_recognition_error": "❌ AI nie rozpoznało wiarygodnie transakcji. Sprawdź zrzut ekranu lub wprowadź wartości ręcznie.",
        "ai_rate_limit": "⏳ Osiągnięto limit zapytań do AI. Spróbuj ponownie za {retry_after} s.",
        "ai_unavailable": "⚠️ Rozpoznawanie AI jest obecnie niedostępne.",
        "ai_accept": "✅ Zaakceptuj propozycję AI",
        "ai_reject": "❌ Odrzuć propozycję AI",
        "ai_missing_fields": "⚠️ AI nie rozpoznało wszystkich wymaganych pól. Żadna transakcja nie została zapisana.",
        # 503, 429
        "ai_high_demand": (
            "⏳ Usługa AI jest obecnie przeciążona. \n"
            "Spróbuj ponownie za chwilę. Transakcja nie została zapisana."
        ),
        # 504
        "ai_timeout": "⚠️ AI zbyt długo nie odpowiada. Spróbuj ponownie za chwilę.",
        "ai_fill_command_hint": "Możesz użyć przycisku poniżej, aby ręcznie uzupełnić komendę i dodać transakcję.",
        # 500, 502
        "ai_server_error": "⚠️ Usługa AI nie odpowiedziała poprawnie. Spróbuj ponownie za chwilę. Transakcja nie została zapisana.",
        # 404
        "ai_model_error": "⚠️ AI jest niedostępne, bo ustawiony model nie istnieje. Transakcja nie została zapisana.",

        # ------ Others ------
        "unknown_option": "Nieznana opcja.",
        "backup_export": "📦 Eksport historii transakcji",
        "backup_error": "❌ Nie udało się wyeksportować historii.",
        "backup_empty": "❌📦 <u>Brak danych do wyeksportowania.</u>\n\n<i>Dodaj najpierw pierwszą transakcję.</i>",
    },
}


def translate(language: str, key: str, **kwargs: str) -> str:
    translations = TRANSLATIONS.get(language, TRANSLATIONS["en"])

    text = translations.get(key, TRANSLATIONS["en"].get(key, key))

    return text.format(**kwargs)
