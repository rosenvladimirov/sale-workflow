# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class SaleOrderLineDate(models.Model):
    _inherit = "sale.order.line.dates"

    product_template_ids = fields.Many2many('product.template', string='Products')
