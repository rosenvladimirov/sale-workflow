# Copyright 2019 Tecnativa - Ernesto Tejeda
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models, _
from odoo.addons import decimal_precision as dp

import logging
_logger = logging.getLogger(__name__)


class SaleOrderLinePriceHistory(models.TransientModel):
    _inherit = "sale.order.line.price.history"

    g_quant_ids = fields.One2many(
        comodel_name='stock.quant',
        compute='_compute_quant_ids',
        string="Global Quant",
        compute_sudo=True,
        help="Get current available quints"
    )
    g_quantity = fields.Float(
        string="Global Quantity on Hand",
        compute='_compute_quant_ids',
        help="Show current available quints"
    )
    g_reserved_quantity = fields.Float(
        string="Global reserved quantity",
        compute='_compute_quant_ids',
        help="Show current reserved quints"
    )

    @api.depends('sale_order_line_id.product_id')
    def _compute_quant_ids(self):
        for record in self:
            record.quant_ids = self.env['stock.quant']
            quants = self.env['stock.quant'].with_context(dict(self._context, company_test=True)).search([('product_id', '=', record.sale_order_line_id.product_id.id),
                                                     ('location_id.usage','=', 'internal')])
            if quants:
                for quant in quants:
                    record.g_quant_ids |= quant
                    record.g_quantity += quant.quantity
                    record.g_reserved_quantity +=quant.reserved_quantity
