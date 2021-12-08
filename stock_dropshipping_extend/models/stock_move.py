# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

import logging

_logger = logging.getLogger(__name__)


class StockMove(models.Model):
    _inherit = "stock.move"

    def _account_entry_move(self):
        _logger.info("DROP SHIPPING %s(%s:%s)" % (self.company_id.anglo_saxon_accounting, self._is_dropshipped(), self._is_dropshipped_returned()))
        if not self.company_id.anglo_saxon_accounting and (self._is_dropshipped() or self._is_dropshipped_returned()):
            location_from = self.location_id
            location_to = self.location_dest_id
            company_from = self.mapped('move_line_ids.location_id.company_id')
            company_to = self.mapped('move_line_ids.location_dest_id.company_id')

            journal_id, acc_src, acc_dest, acc_valuation = self._get_accounting_data_for_valuation()
            if location_from and location_from.usage == 'customer':  # goods returned from customer
                self.with_context(force_company=company_to.id)._create_account_move_line(acc_dest, acc_valuation, journal_id)
            else:
                self.with_context(force_company=company_to.id)._create_account_move_line(acc_src, acc_valuation, journal_id)
            if location_to and location_to.usage == 'supplier':  # goods returned to supplier
                self.with_context(force_company=company_from.id)._create_account_move_line(acc_valuation, acc_src, journal_id)
            else:
                self.with_context(force_company=company_from.id)._create_account_move_line(acc_valuation, acc_dest, journal_id)
        else:
            super(StockMove, self)._account_entry_move()