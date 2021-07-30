# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import _, api, fields, models


import logging

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _prepare_sale_order_line_set_data(self, sale_order_id, set, set_line, qty, set_id, max_sequence=0, old_qty=0,
                                          old_pset_qty=0, split_sets=False):
        res = super(SaleOrder, self)._prepare_sale_order_line_set_data(sale_order_id, set, set_line, qty, set_id,
                                                                       max_sequence=max_sequence, old_qty=old_qty,
                                                                       old_pset_qty=old_pset_qty, split_sets=split_sets)
        res.update({
            'lot_id': set_line.lot_id.id,
        })
        return res
