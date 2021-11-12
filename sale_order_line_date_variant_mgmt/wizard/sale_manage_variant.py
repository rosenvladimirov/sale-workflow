# Copyright 2016-2018 Tecnativa - Pedro M. Baeza
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import odoo.addons.decimal_precision as dp
from odoo import api, models, fields

import logging
_logger = logging.getLogger(__name__)


class SaleManageVariant(models.TransientModel):
    _inherit = 'sale.manage.variant'

    requested_date_ids = fields.Many2many("sale.order.line.dates", string="Requested dates plan")

    @api.model
    def _get_order_line_values(self, value_x, value_y, order_line):
        res = super(SaleManageVariant, self)._get_order_line_values(value_x, value_y, order_line)
        if order_line.requested_date_ids:
            res.update({
                'requested_date_ids': [(6, False, order_line.requested_date_ids.ids)]
            })
        return res

    @api.model
    def _get_new_order_line(self, sale_order, product, qty):
        res = super(SaleManageVariant, self)._get_new_order_line(sale_order, product, qty)
        if self.requested_date_ids:
            res.update({
                'requested_date_ids': [(6, False, self.requested_date_ids.ids)]
            })
        return res

    @api.model
    def _get_update_order_line(self, sale_order, product, qty):
        res = super(SaleManageVariant, self)._get_update_order_line(sale_order, product, qty)
        if self.requested_date_ids:
            res.update({
                'requested_date_ids': [(6, False, list(set(sale_order.requested_date_ids.ids +
                                                           self.requested_date_ids.ids)))]
            })
        return res


class SaleManageVariantLine(models.TransientModel):
    _inherit = 'sale.manage.variant.line'

    requested_date_ids = fields.Many2many("sale.order.line.dates", string="Requested dates plan")
