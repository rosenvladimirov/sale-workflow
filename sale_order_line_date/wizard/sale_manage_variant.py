# Copyright 2016-2018 Tecnativa - Pedro M. Baeza
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

import odoo.addons.decimal_precision as dp
from odoo import api, models, fields


class SaleManageVariant(models.TransientModel):
    _name = 'sale.manage.variant'

    requested_date_ids = fields.Many2many("sale.order.line.dates", string="Requested dates plan")

    @api.model
    def _get_order_line(self, sale_order, product, qty):
        res = super(SaleManageVariant, self)._get_order_line(sale_order, product, qty)
        if self.requested_date_ids:
            res['requested_date_ids'] = self.requested_date_ids
        return res