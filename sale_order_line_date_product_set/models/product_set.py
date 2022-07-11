# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import fields, models, api, tools, _

import logging
_logger = logging.getLogger(__name__)


class ProductSet(models.Model):
    _inherit = 'product.set'

    requested_date_id = fields.Many2one('sale.order.line.dates', 'Requested dates plan')
    product_tmpl_id = fields.Many2one('product.template', 'Base on product template')
